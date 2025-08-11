from num2words import num2words

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class InheritPurchaseOrder(models.Model):
    _order = 'id desc'
    _inherit = 'purchase.order'

    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'PO Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Approved'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)
    rfq_id = fields.Many2one('request.for.quotation', string='RFQ ID')
    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', compute='_compute_approval_config_id', store=True
    )

    def _get_default_approval_stage(self):
        return self.env['approval.line'].search(
            [('config_id.approval_type', '=', 'po'), ('company_id', '=', self.env.company.id)],
            order="sequence asc", limit=1
        ).id

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage",
        domain="[('config_id', '=', approval_config_id), ('company_id', '=', company_id), ('config_id', '!=', False)]",
        default=_get_default_approval_stage,
        copy=False, tracking=True,
    )
    approval_history_line_ids = fields.One2many(
        'po.approval.history', 'po_id', string="Approval History")
    is_user_approver = fields.Boolean(string='Is User Approver', compute='_compute_is_user_approver')
    qo_id = fields.Many2one('quotation.order', string='Quotation Order')
    requisition_master_ids = fields.Many2many(
        'requisition.master', string="Purchase Requisition", store=True
    )
    comparative_statement_id = fields.Many2one('comparative.statement', string="Comparative Statement")
    company_person_id = fields.Many2one(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Company Contract Person'
    )
    company_approver_id = fields.Many2one(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Company Approver Person'
    )
    company_responsible_person_ids = fields.Many2many(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Company Responsible Person'
    )
    vendor_contact_person_id = fields.Many2one(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Vendor Contract Person'
    )
    email_subject = fields.Char("Email Subject")
    email_top_body = fields.Html("Email Body")
    email_bottom_body = fields.Html("Email Body Bottom Part")
    general_terms = fields.Html("General Terms")
    purchase_payment_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase'),
            ('local_purchase', 'Local Purchase')
        ], string="Purchase Types", default="cash_purchase"
    )

    @api.model_create_multi
    def create(self, vals_list):
        res = super(InheritPurchaseOrder, self).create(vals_list)
        for vals in vals_list:
            if not vals.get('order_line'):
                raise ValidationError(_("Please add at least one PO line!"))
        return res

    # def write(self, vals):
    #     # Only check if requisition(s) exist
    #     if self.requisition_master_ids and vals.get('order_line'):
    #         valid_requisition_ids = self.requisition_master_ids.ids
    #
    #         for line in vals['order_line']:
    #             if line[0] == 0:  # (0, 0, {vals}) - New line
    #                 line_vals = line[2]
    #                 requisition_id = line_vals.get('requisition_id')
    #
    #                 if not requisition_id or requisition_id not in valid_requisition_ids:
    #                     product_name = self.env['product.product'].browse(
    #                         line_vals.get('product_id')).display_name or 'Unknown'
    #                     raise UserError(_(
    #                         "You cannot add product '%s' because it is not linked to any of the existing Purchase Requisitions."
    #                     ) % product_name)

    @api.depends('company_id')
    def _compute_approval_config_id(self):
        for record in self:
            approval = self.env['approval.config'].search(
                [('approval_type', '=', 'po'), ('company_id', '=', record.company_id.id)], limit=1,
            )
            record.approval_config_id = approval.id if approval else False

    @api.onchange('approval_config_id')
    def onchange_approval_config_id(self):
        for rec in self:
            if rec.approval_config_id:
                rec.stage_id = self.env["approval.line"].search([
                    ('config_id', '=', rec.approval_config_id.id)
                ], limit=1).id

    @api.onchange('rfq_id')
    def _onchange_rfq_id(self):
        if self.rfq_id:
            self.requisition_master_ids = [(6, 0, self.rfq_id.requisition_master_ids.ids)]

    def total_amount_inwords(self):
        self.ensure_one()
        # Convert the number to words using num2words
        amount_in_words = num2words(self.amount_untaxed, lang='en')  # Use 'en_IN' for the Indian numbering system

        # Customize the output based on your requirements
        if self.currency_id.name == 'BDT':
            amount_in_words = 'BDT ' + amount_in_words.upper() + ' ONLY.'
        elif self.currency_id.name == 'USD':
            amount_in_words = 'USD ' + amount_in_words.upper() + ' ONLY.'
        # Add more currencies as needed
        return amount_in_words

    def final_approved(self):
        for rec in self:
            final_approved = self.env['po.approval.history'].search(
                [('action_type', '=', 'authorized')],
                order='id desc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )
            return final_approved.user_id.name

    def get_user_department(self):
        for rec in self:
            employee = self.env['hr.employee'].sudo().search([('user_id', '=', rec.user_id.id)], limit=1)

            # Get department
            if not employee.department_id.name:
                return
            return employee.department_id.name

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

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.po',
            'target': 'new',
            'view_mode': 'form',
            'context': {
                'po_id': self.id,  # Pass the current record ID dynamically
            },
        }

    def approve_po(self):
        for record in self:
            # Validation: Check if there are any product lines in the purchase order
            if not record.order_line:
                raise ValidationError(_("No products added to the Purchase Order. Please add products to proceed."))

            # Validation: Check if the approval config exists
            approval_config = record.approval_config_id

            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('company_id', '=', record.company_id.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )

            # Prepare history data
            history_data = {
                'action_type': 'authorized',
                'po_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage and self.env.user in record.stage_id.user_ids:
                # Move to the next stage and update the state to 'approval_pending'
                record.write({'stage_id': next_stage.id})

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            elif next_stage and self.env.user not in next_stage.user_ids:
                raise UserError(_("You are not allowed to approve this stage."))

            elif record.state in ('draft', 'sent'):
                # Mark the purchase order as approved
                record.button_confirm()
                self.write({'state': 'done', 'priority': '0'})

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            else:
                # If no next stage remains, raise an error
                raise ValidationError(_("No Approval Remaining"))


class PurchaseOrderLineExt(models.Model):
    _inherit = 'purchase.order.line'

    rfq_id = fields.Many2one('request.for.quotation', string='RFQ ID', compute='compute_rfq_and_rfq_line')
    requisition_id = fields.Many2one('requisition.master')
    requisition_line_id = fields.Many2one('requisition.product.service')

    @api.depends('order_id.rfq_id')
    def compute_rfq_and_rfq_line(self):
        for rec in self:
            rec.rfq_id = rec.order_id.rfq_id.id

    @api.depends('order_id.qo_id')
    def _compute_price_unit_and_date_planned_and_name(self):
        res = super()._compute_price_unit_and_date_planned_and_name()
        for line in self:
            if line.order_id.qo_id and line.requisition_id:
                for qo_line in line.order_id.qo_id.quotation_line_ids:
                    if qo_line.product_id == line.product_id and qo_line.pr_line_id == line.requisition_line_id:
                        line.price_unit = qo_line.unit_price
            elif not line.order_id.qo_id and line.requisition_id:
                line.price_unit = line.requisition_line_id.unit_price
            else:
                line.price_unit = 0.0
        return res
