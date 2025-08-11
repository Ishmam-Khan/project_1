from datetime import datetime
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class RequestForQuotation(models.Model):
    _name = 'request.for.quotation'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Request For Quotation'
    _order = "name desc"

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    initiator = fields.Many2one(
        'res.users', string='Initiator', default=lambda self: self.env.user, readonly=True
    )
    department_name = fields.Many2one(
        'hr.department', string='Department', default=lambda self: self.env.user.department_id.id
    )
    requisition_date = fields.Date(string='Requisition Date', default=fields.Date.context_today, help='Requisition Date.')
    qo_deadline_date = fields.Date(string='RFQ Deadline Date')
    state = fields.Selection(
        [
            ('draft', "Draft"), ('approval_pending', "Approval Pending"),
            ('done', "Approved"), ('closed', 'Closed'), ('cancel', "Cancel"),
        ],
        default='draft', string="State", tracking=True, required=True, readonly=True
    )
    remarks = fields.Text(translate=True)
    line_ids = fields.One2many(
        comodel_name='request.for.quotation.line', inverse_name='rfq_id', string="RFQ Line", tracking=True
    )
    rfq_approval_history_ids = fields.One2many(
        comodel_name='rfq.approval.history', inverse_name='rfq_id', string="Approval History", copy=True, auto_join=True
    )
    approval_config_id = fields.Many2one(
        'approval.config', domain="[('approval_type', '=', 'rfq'), ('company_id', '=', company_id)]",
        string='Approval Type', compute='_compute_approval_config_id', store=True
    )
    def _get_default_approval_stage(self):
        return self.env['approval.line'].search(
            [('config_id.approval_type', '=', 'rfq'), ('company_id', '=', self.env.company.id)],
            order="sequence asc", limit=1
        ).id

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage",
        domain="[('config_id', '=', approval_config_id), ('company_id', '=', company_id), ('config_id', '!=', False)]",
        default=_get_default_approval_stage, copy=False, tracking=True,
    )
    user_can_approve = fields.Boolean(
        "Can Approve", default=False, compute="_compute_user_requisition_can_approve",
    )
    is_user_approver = fields.Boolean(string='Is User Approver', compute='_compute_is_user_approver')
    company_id = fields.Many2one(
        comodel_name='res.company', readonly=True, default=lambda self: self.env.user.company_id
    )
    recommender = fields.Many2one(string='Recommender', comodel_name='res.users', store=True)
    approver = fields.Many2one(string='Approver', comodel_name='res.users', store=True)
    requisition_master_ids = fields.Many2many('requisition.master', string="Purchase Requisition IDs")
    po_count = fields.Integer(string='PO count', default=0, compute='compute_po_count')

    quotation_count = fields.Integer(compute='_compute_quotation_count')
    quotation_order_ids = fields.One2many('quotation.order', 'rfq_id', string="Quotation Orders")
    comparative_statement_id = fields.Many2one('comparative.statement', string="Comparative Statement")

    @api.depends('company_id')
    def _compute_approval_config_id(self):
        for record in self:
            approval = self.env['approval.config'].search(
                [('approval_type', '=', 'rfq'), ('company_id', '=', record.company_id.id)], limit=1,
            )
            record.approval_config_id = approval.id if approval else False

    def button_view_cs(self):
        self.ensure_one()
        return {
            'name': 'Comparative Statement',
            'view_mode': 'form',
            'res_model': 'comparative.statement',
            'type': 'ir.actions.act_window',
            'res_id': self.comparative_statement_id.id,
            'target': 'current',
        }

    @api.depends('quotation_order_ids')
    def _compute_quotation_count(self):
        for rec in self:
            rec.quotation_count = len(rec.quotation_order_ids)

    def button_view_quotation(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('View Quotation'),
            'res_model': 'quotation.order',
            'target': 'current',
            'view_mode': 'list,form',
            'domain': [('rfq_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def prepare_cs_product_lines(self, rfq):
        """Prepare the product lines for the Comparative Statement."""
        cs_product_lines = []
        for line in rfq.line_ids:
            cs_product_lines.append((0, 0, {
                'rfq_id': rfq.id,
                'pr_id': line.requisition_id.id,
                'pr_line_id': line.requisition_line_id.id,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_uom_qty,
                'uom_id': line.uom_id.id
            }))

        return cs_product_lines

    def button_generate_cs(self):
        for rfq in self:
            # Check if a Comparative Statement already exists for this RFQ
            existing_cs = self.env['comparative.statement'].sudo().search([('rfq_id', '=', rfq.id)], limit=1, order="id desc")

            # if existing_cs:
            #     raise UserError(_("A Comparative Statement already exists for this RFQ!"))

            if rfq.qo_deadline_date < datetime.now().date():
                # check if quotation deadline date has passed
                raise UserError(_("RFQ deadline date has passed."))

            if existing_cs.state == 'approved':
                # check if the Comparative Statement has already been approved
                raise UserError(_("This Comparative Statement has already been approved."))

            approved_quotations = rfq.quotation_order_ids.filtered(lambda q: q.state == 'approved')

            if not approved_quotations:
                raise UserError(_("No approved quotations available for generating a Comparative Statement."))

            # Create Comparative Statement Lines
            cs_lines = []

            for quotation in approved_quotations:
                cs_lines.append((0, 0, {
                    'rfq_id': rfq.id,
                    'quotation_order_id': quotation.id,
                    'requisition_master_ids': rfq.requisition_master_ids.ids,
                    'partner_id': quotation.partner_id.id,
                    'total_price': quotation.total_price,
                }))

            # Prepare product lines for Comparative Statement
            cs_product_lines = self.prepare_cs_product_lines(rfq)

            if not cs_lines:
                raise UserError(_("No quotations available for generating a Comparative Statement."))
            if not cs_product_lines:
                raise UserError(_("No product lines available for generating a Comparative Statement."))

            # Create Comparative Statement
            if existing_cs:
                existing_cs.cs_line_ids.unlink()
                existing_cs.cs_product_line_ids.unlink()

                existing_cs.sudo().write({
                    'cs_line_ids': cs_lines,
                    'cs_product_line_ids': cs_product_lines,
                })
                return self.return_to_cs_view(existing_cs.id)
            else:
                cs = self.env['comparative.statement'].sudo().create([{
                    'rfq_id': rfq.id,
                    'user_id': self.env.user.id,
                    'date': fields.Date.context_today(self),
                    'company_id': rfq.company_id.id,
                    'requisition_master_ids': rfq.requisition_master_ids.ids,
                    'cs_line_ids': cs_lines,
                    'cs_product_line_ids': cs_product_lines,
                }])

                rfq.sudo().write({'comparative_statement_id': cs.id})
                return self.return_to_cs_view(cs.id)

    def return_to_cs_view(self, cs_id):
            return {
                'type': 'ir.actions.act_window',
                'name': _('Comparative Statement'),
                'res_model': 'comparative.statement',
                'view_mode': 'list,form',
                'domain': [('id', '=', cs_id)],
                'target': 'current',
                'context': {'create': False, 'edit': False, 'delete': False}
            }

    @api.model_create_multi
    def create(self, vals_list):
        # Generate the sequence number
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code('request.for.quotation', requested_date) or '/'
                # Add your custom string to the sequence number
                custom_string = 'RFQ-'  # Example custom string
                vals['name'] = new_seq

        # Create the RFQ
        rfq = super(RequestForQuotation, self).create(vals_list)

        # Log the creation in approval history
        self.env['rfq.approval.history'].create(
            {
                'action_type': 'create',
                'rfq_id': rfq.id,
                'stage_id': rfq.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }
        )
        return rfq

    def action_for_generate_quotation_order(self):
        qo_lines = []
        for rfq in self:
            existing_cs = self.env['comparative.statement'].sudo().search([('rfq_id', '=', rfq.id)], limit=1)

            if rfq.qo_deadline_date < datetime.now().date():
                # check if quotation deadline date has passed
                raise UserError(_("RFQ deadline date has passed."))

            if existing_cs.state == 'approved':
                # check if the Comparative Statement has already been approved
                raise UserError(_("This Comparative Statement has already been approved."))

            qo_lines.extend([(0, 0, {
                'rfq_id': rfq.id,
                'rfq_line_id': line.id,
                'purchase_requisition_id': line.requisition_id.id,
                'pr_line_id': line.requisition_line_id.id,
                'product_id': line.product_id.id,
                'specification': line.specification,
                'quantity': line.product_uom_qty,
                'uom_id': line.uom_id.id,
                'unit_price': line.unit_price,
            }) for line in rfq.line_ids])

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate QO'),
            'res_model': 'quotation.order',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_rfq_id': self.id,
                'default_purchase_requisition_ids': self.requisition_master_ids.ids,
                'default_quotation_line_ids': qo_lines,
            }
        }

    def compute_po_count(self):
        for rec in self:
            rec.po_count = self.env['purchase.order'].search_count(
                [('rfq_id', '=', self.id)]
            )

    def action_get_po(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Order',
            'view_mode': 'list,form',
            'res_model': 'purchase.order',
            'domain': [('rfq_id', '=', self.id)],
            'context': "{'create': False}"
        }

    def review_rfq(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('RFQ Review'),
            'res_model': 'rfq.review.wizard',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'rfq_id': self.id,
            },
        }

    def unlink(self):
        for record in self:
            if record.state not in ('draft', 'cancel'):
                raise UserError(_("You cannot delete a record that is not in draft state."))

        # Adjusted field name
        self.mapped('rfq_approval_history_ids').unlink()

        return super(RequestForQuotation, self).unlink()

    @api.onchange('approval_config_id')
    def onchange_approval_config_id(self):
        for rec in self:
            if rec.approval_config_id:
                rec.stage_id = self.env["approval.line"].search(
                    [('config_id', '=', rec.approval_config_id.id)], limit=1
                ).id

    def _compute_user_requisition_can_approve(self):
        for records in self:
            if records.sudo().stage_id.self_approval:
                if self.env.user in records.stage_id.initiator_id:
                    records.sudo().user_can_approve = True
                    return
            else:
                current_sequence = records.stage_id.sequence
                next_stage = self.env['approval.line'].sudo().search(
                    [
                        ("sequence", ">", current_sequence),
                        ("config_id.approval_type", "=", 'purchase_requisition')
                    ],
                    limit=1,
                )
                records.sudo().user_can_approve = (
                        self.env.user
                        in next_stage.approval_template_ids.mapped("user_ids")
                        + next_stage.approval_template_ids.mapped("group_ids.users")
                )

    @api.depends('stage_id.user_ids')
    def _compute_is_user_approver(self):
        for rec in self:
            is_erp_manager = False
            has_approval_access = self.env.user in rec.stage_id.user_ids

            # Check if the current user is in the 'erp_manager' group
            erp_manager_group = self.env.ref('base.group_erp_manager')
            if erp_manager_group and self.env.user in erp_manager_group.users:
                is_erp_manager = True
            rec.is_user_approver = has_approval_access or is_erp_manager

    def action_approval_cancel(self):
        for records in self:
            if records.state in ('done', 'cancel'):
                raise ValidationError(_("You cannot cancel Approval Data in Done or Draft stage"))
            records.state = 'cancel'

    def confirm(self):
        for record in self:
            record.sudo().write({"state": "approval_pending"})

    def rfq_send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('SendBack Note'),
            'res_model': 'sent.back.wizard.rfq',
            'target': 'new',
            'view_mode': 'form',
            'context': {
                'rfq_id': self.id,
            },
        }

    def approve_rfq(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            if not record.line_ids:
                raise ValidationError(_("No products added to the requisition. Please add products to proceed."))

            approval_config = record.approval_config_id
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = record.stage_id.sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ], order='sequence asc', limit=1
            )
            # Prepare history data
            history_data = {
                'action_type': 'authorized',
                'rfq_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage and self.env.user in record.stage_id.user_ids:
                # If the next stage is the final stage, mark the requisition as done
                record.write({'stage_id': next_stage.id, 'state': 'approval_pending'})

                # Create the approval history record
                self.env['rfq.approval.history'].create(history_data)
            elif next_stage and self.env.user not in next_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            elif record.state == 'approval_pending':
                record.write({'state': 'done'})
                self.env['rfq.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))


class RequestForQuotationLine(models.Model):
    _name = 'request.for.quotation.line'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Request For Quotation Line'

    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation', string="RFQ Reference",
        required=True, ondelete='cascade', index=True, copy=False
    )
    product_id = fields.Many2one(comodel_name='product.product', string='Product', required=True, ondelete='restrict')
    product_uom_qty = fields.Float(string='Quantity', required=True, tracking=True)
    uom_id = fields.Many2one(comodel_name='uom.uom', string='Unit of Measure', store=True)
    unit_price = fields.Float(string="Estimated Unit Price", default=1.0)
    price_subtotal = fields.Float(string="Subtotal", default=1.0)
    remarks = fields.Text(string='Remarks', translate=True)
    specification = fields.Text(string='Specification')
    requisition_id = fields.Many2one('requisition.master')
    requisition_line_id = fields.Many2one('requisition.product.service')

    @api.onchange('product_uom_qty', 'unit_price')
    def _compute_price_subtotal(self):
        for rec in self:
            if rec.product_uom_qty and rec.unit_price:
                rec.price_subtotal = rec.product_uom_qty * rec.unit_price
