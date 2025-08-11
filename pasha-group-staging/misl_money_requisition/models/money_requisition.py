from datetime import datetime

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class MislMoneyRequisition(models.Model):
    _name = 'money.requisition'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Money Requisition'
    _order = 'id desc'
    _rec_name = "name"

    name = fields.Char(
        string='Money Requisition Reference', copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('money.requisition'),
        readonly=True, store=True
    )
    AVAILABLE_PRIORITIES = [
        ('0', 'Low'),
        ('1', 'Normal'),
        ('2', 'Urgent'),
        ('3', 'Most Urgent'),
    ]
    priority = fields.Selection(
        AVAILABLE_PRIORITIES, string='Priority', index=True,
        default=AVAILABLE_PRIORITIES[0][0])

    indentor_name = fields.Many2one(
        "res.users", string="Name of Indentor", default=lambda self: self.env.user)
    employee_id = fields.Many2one(
        'hr.employee',
        "Employee",
        default=lambda self: self._default_employee(),
        required=False,
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True,
    )

    iou_journal_id = fields.Many2one(related="employee_id.employee_iou_journal_id", string='IOU Journal',
                                     domain="[('type', 'in', ('general', 'purchase'))]",
                                     help='This journal from HR Employee->Setting Tab->'
                                          'Employee IOU Accounting:'
                                          'Selection of Available Journal',
                                     tracking=True)
    iou_account_id = fields.Many2one(related="employee_id.employee_iou_account_id",
                                     string="Iou Account", tracking=True, store=True)
    account_move_id = fields.Many2one('account.move', string='IOU Journal Entry', readonly=True)
    iou_total_money_amount = fields.Float(string='IOU Money Amount',
                                          compute="_compute_iou_total_amount", store=True, tracking=True)
    remaining_amount = fields.Float(compute='_compute_remaining_amount', store=True)
    adjusted_amount = fields.Float(string='Adjusted Amount', compute='_compute_adjusted_amount', tracking=True,
                                   store=True)

    disbursed_date = fields.Date(string='Disbursed Date', readonly=False, tracking=True, default=fields.Date.today)

    returned_date = fields.Date(string='Returned Date', tracking=True, readonly=True)

    adjustment_move_id = fields.Many2one('account.move', string='Adjustment Journal Entry')
    reason_of_iou = fields.Text(string='IOU Reason', tracking=True)

    #
    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal',
                                         domain="[('type', 'in', ('bank', 'cash'))]")

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'money'), ('company_id', '=', company_id)]",
                                        readonly=True, help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'money'),
                                             ('company_id', '=', self.env.company.id)],
                                            order="sequence asc", limit=1)
                                        )

    adjustment_line_ids = fields.One2many(
        'money.requisition.adjustment.line',
        'money_requisition_id',
        string='Adjustment History'
    )

    purchase_requisition_count = fields.Integer(
        compute="_compute_purchase_requisition", string="No. of Purchase Requisition"
    )
    project_id = fields.Many2one(
        'project.project',
        string='Project'
    )

    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.company.currency_id)

    is_from_wizard = fields.Boolean(string='Is From Wizard', default=False)
    remaining_history_ids = fields.One2many(
        'money.requisition.remaining.history.line',
        'money_requisition_id',
        string='IOU Remaining History'
    )

    # total iou line money amount:
    @api.depends('product_service_money_req_ids.price_subtotal')
    def _compute_iou_total_amount(self):
        for rec in self:
            if rec.product_service_money_req_ids:
                rec.iou_total_money_amount = sum(rec.product_service_money_req_ids.mapped('price_subtotal'))
            else:
                rec.iou_total_money_amount = 0

    # expense calculation:
    @api.depends('adjustment_line_ids', 'adjustment_line_ids.adjusted_amount')
    def _compute_adjusted_amount(self):
        for record in self:
            record.adjusted_amount = sum(record.adjustment_line_ids.mapped('adjusted_amount'))

    # remaining money amount calculation for Pasha from expense
    @api.depends('iou_total_money_amount', 'adjusted_amount', 'state')
    def _compute_remaining_amount(self):
        for record in self:
            if record.state != 'disbursed':
                record.remaining_amount = 0
            else:
                record.remaining_amount = record.iou_total_money_amount - record.adjusted_amount

    # iou disburse functionality button for money requisition
    def action_create_journal_entry(self):
        for iou in self:
            # if not iou.iou_account_id or not iou.payment_journal_id or not iou.iou_journal_id:
            if not iou.payment_journal_id or not iou.iou_journal_id:
                # raise UserError(_('Please select both IOU Account and Payment Journal to create journal entries.'))
                raise UserError(_('Please select both IOU Journal and Payment Journal to create journal entries.'))

            # Prepare the journal entry values
            move_vals = {
                'ref': iou.name,
                'date': iou.disbursed_date,
                'journal_id': iou.iou_journal_id.id,

                'line_ids': [
                    # Debit entry for the Loan Account
                    (0, 0, {
                        # 'account_id': iou.iou_account_id.id,
                        'account_id': iou.iou_journal_id.default_account_id.id,
                        'name': "{}-{}-{}".format(iou.name, iou.employee_id.name, iou.reason_of_iou),
                        'debit': iou.iou_total_money_amount,
                        'credit': 0.0,
                    }),

                    # Credit entry for the Payment Journal
                    (0, 0, {
                        'account_id': iou.payment_journal_id.default_account_id.id,
                        'name': "{}-{}-{}".format(iou.name, iou.employee_id.name, iou.reason_of_iou, ''),
                        'credit': iou.iou_total_money_amount,  # Credit pay(bank/cash)
                        'debit': 0.0,
                    }
                     )
                ]

            }

            # # Create the account move (journal entry)
            move = self.env['account.move'].create(move_vals)
            move.action_post()

            # # Store the created journal entry in the loan record
            iou.account_move_id = move.id

            # # Optionally, update the loan state to reflect the creation of the journal entry
            iou.state = 'disbursed'
            iou.disbursed_date = datetime.today()

    # Remaining Amount of money_amount from employee-linked account
    def action_register_return_remaining(self):

        return {
            'name': _('Return Remaining Payment Amount'),
            'res_model': 'payment.return.journal.wizard',
            'view_mode': 'form',
            'views': [[False, 'form']],
            'context': {
                'default_money_requisition_id': self.id,
                # Pass more defaults if needed
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    # triggering to action_return_remaining in wizard

    def _default_employee(self):
        return self.env["hr.employee"].search(
            [("user_id", "=", self.env.user.id), ('company_id', '=', self.company_id.id)], limit=1
        )

    @api.onchange('company_id')
    def _onchange_company_id_clear_employee(self):
        if self.employee_id and self.employee_id.company_id != self.company_id:
            self.employee_id = False
        else:
            employee = self.env['hr.employee'].search([
                ('user_id', '=', self.env.user.id),
                ('company_id', '=', self.company_id.id)
            ], limit=1)
            if employee:
                self.employee_id = employee

    department_id = fields.Many2one(
        "hr.department", string="Department", related="employee_id.department_id", tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirmed", "Approval Pending"),
            ("approved", "Approved"),
            ('disbursed', "Disbursed"),
            ('adjusted', 'Adjusted'),
            ('closed', "Closed"),
            ("cancel", "Cancelled"),
        ],
        string="Status",
        copy=False,
        default="draft",
        readonly=True,
        required=True,

    )
    is_approved = fields.Boolean(
        string="Is Approved",
        default=False
    )
    money_requisition_approval_history_ids = fields.One2many('money.requisition.approval.history',
                                                             'money_requisition_id', string='Approval History',
                                                             readonly=True)

    purchase_requisition_linked_domain_ids = fields.Many2many(
        'requisition.master',
        compute='_compute_purchase_requisition_domain_linked_ids',
        store=False
    )
    purchase_requisition_reference_ids = fields.Many2many(
        'requisition.master',
        'money_requisition_id',
        'money_tab_id',
        'money_req_line_id',
        string='Purchase Requisitions'
    )

    designation = fields.Char(string='Designation', related="employee_id.job_title")
    submitted_user = fields.Many2one('res.users', default=lambda self: self.env.user)
    date = fields.Datetime(string='Date', default=lambda self: fields.Datetime.now(),
                           help='Money Requisition Creation Date')
    product_service_money_req_ids = fields.One2many(
        "money.requisition.product.line", "money_requisition_id", copy=True
    )

    def confirm(self):
        for rec in self:
            if not rec.employee_id:
                raise ValidationError(_('Please Select Employee Before Confirm.'))
            if not rec.iou_journal_id:
                raise ValidationError(_('Please Set The IOU Journal From Employee Settings .'))
            rec.sudo().write({"state": "confirmed"})

    def approve(self):
        for rec in self:
            rec.ensure_one()
            current_stage = rec.approval_stage_id
            next_stage = rec.env['approval.line'].search([
                ('config_id.approval_type', '=', 'money'),
                ('sequence', '>', current_stage.sequence), ('company_id', '=', rec.env.company.id)
            ], order='sequence', limit=1)

            if next_stage and rec.env.user in current_stage.user_ids:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.approval_stage_id = next_stage.id
                rec.state = 'confirmed'
            elif next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")
            elif not next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            else:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.write({
                    'is_approved': True,
                    'state': 'approved'
                })

    # sent back and history data for money requisition:

    def _create_history_data(self, action_type, from_stage, to_stage, notes='', is_send_back=False):
        self.env['money.requisition.approval.history'].create({
            'action_type': action_type,
            'from_stage': from_stage.id if from_stage else False,
            'to_stage': to_stage.id if to_stage else False,
            'money_requisition_id': self.id,
            'user_id': self.env.user.id,
            'date': fields.Datetime.now(),
            'send_back_note': notes,
            'is_send_back': is_send_back
        })

    #
    def action_send_back(self):
        return {
            'name': "Money Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.money.sent.back.wizard',
            'view_id': self.env.ref('misl_money_requisition.sent_back_money_wizard_form').id,
            'target': 'new',
        }

    def sent_approval_back(self, notes='', is_send_back=False):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'money'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in current_stage.user_ids:
            self._create_history_data('sent_approval_back', current_stage, previous_stage, notes=notes,
                                      is_send_back=is_send_back)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'confirmed'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def action_cancel(self):
        for record in self:
            if not record.state == "cancel":
                record.state = "cancel"
                history_data = {
                    'action_type': 'cancel',
                    'from_stage': record.approval_stage_id.id,
                    'to_stage': False,
                    'money_requisition_id': record.id,
                    'user_id': record.env.user.id,
                    'date': fields.Datetime.now()
                }
                record.env['money.requisition.approval.history'].create(history_data)
            else:
                raise ValidationError(_("This Requisition is already in Cancel Stage"))

    def action_draft(self):
        for record in self:
            if record.state == "cancel":
                record.state = "draft"
                history_data = {
                    'action_type': 'reset',
                    'from_stage': record.approval_stage_id.id,
                    'to_stage': False,
                    'requisition_id': record.id,
                    'user_id': record.env.user.id,
                    'date': fields.Datetime.now()
                }

                new_stage_id = record.env["approval.line"].search(
                    [("approval_type", "=", 'money')],
                    order="sequence asc",
                    limit=1,
                )
                # record.stage_id = new_stage_id.id
                record.approval_stage_id = new_stage_id.id
                history_data['to_stage'] = new_stage_id.id
                record.env['money.requisition.approval.history'].create(history_data)

            else:
                raise ValidationError(
                    _("Requisition can only be set to draft from cancel stage")
                )

    @api.model_create_multi
    def create(self, vals_list):
        for rec in vals_list:
            if rec.get('name', _("New")) == _("New"):
                # sequence = '/'
                rec['name'] = self.env['ir.sequence'].next_by_code('money.requisition.sequence') or _("New")
        return super(MislMoneyRequisition, self).create(vals_list)

    # making default name sequence with money amount combination for pasha

    # def name_get(self):
    #     res = []
    #     for rec in self:
    #         display_name = f"{rec.name} #{int(rec.remaining_amount)}"
    #         res.append((rec.id, display_name))
    #     return res
    #

    def _compute_display_name(self):
        for rec in self:
            if not rec.name:
                rec.name = _("New")
            rec.display_name = f"{rec.name} ({int(rec.remaining_amount)} ৳)"

    # duplicate selection removal of PR from MR:

    @api.depends('purchase_requisition_reference_ids')
    def _compute_purchase_requisition_domain_linked_ids(self):
        for rec in self:
            all_ids = self.env['requisition.master'].search([
                ("requisition_type", "=", "purchase"),
                ("state", "=", "approved")
            ])
            selected_ids = rec.purchase_requisition_reference_ids.ids

            def has_remaining_qty(req):
                for line in req.product_service_req_id:
                    actual_remaining = line.product_qty - sum(
                        line.money_money_requisition_line_ids.filtered(
                            lambda l: l.requisition_id.state != 'cancel'
                        ).mapped('product_qty')
                    )
                    if actual_remaining > 0:
                        return True
                return False

            filtered = all_ids.filtered(lambda r: r.id not in selected_ids and has_remaining_qty(r))
            rec.purchase_requisition_linked_domain_ids = filtered

    @api.onchange("purchase_requisition_reference_ids")
    def onchange_purchase_requisition_reference_ids(self):
        for rec in self:
            if rec.purchase_requisition_reference_ids:
                purchase_dict_list = self._prepare_purchase_requisition_line_vals(rec)
                rec.product_service_money_req_ids = [(5, 0, [])]
                rec.product_service_money_req_ids = [
                    (0, 0, purchase_dict_item) for purchase_dict_item in purchase_dict_list
                ]
            else:
                rec.product_service_money_req_ids = [(5, 0, [])]
                # rec.purchase_requisition_reference_ids = False

    def _prepare_purchase_requisition_line_vals(self, rec):
        purchase_dict_list = []
        for line in rec.purchase_requisition_reference_ids.product_service_req_id:

            actual_remaining = line.product_qty - sum(line.money_money_requisition_line_ids.filtered(
                lambda l: l.requisition_id.state != 'cancel').mapped('product_qty'))
            if actual_remaining == 0:
                pass
            else:
                purchase_dict_list.append(
                    {
                        "product_id": line.product_id.id,
                        "product_uom_id": line.product_uom_id.id,
                        "product_qty": actual_remaining,
                        "requisition_id": rec.id,

                        # "received_qty": 0,
                        "reason": line.reason,
                        "purpose": line.purpose,
                        "money_requisition_lines_id": line.id,
                        # 'periodic_budget_qty': line.periodic_budget_qty
                    }
                )
        return purchase_dict_list

    # Total Purchase requisition count from Money requisition:
    def _compute_purchase_requisition(self):
        for purchase_requisition in self:
            purchase_requisition.purchase_requisition_count = len(
                purchase_requisition.purchase_requisition_reference_ids)

    def action_purchase_requisition_list_counter(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Requisition'),
            'res_model': 'requisition.master',
            'target': 'current',
            'view_mode': 'list,form',
            'domain': [('requisition_type', '=', 'purchase'),
                       ('id', 'in', [purchase_id.id for purchase_id in self.purchase_requisition_reference_ids])],
            'context': {'create': False, 'edit': True, 'delete': True}
        }

    # Disallowing to delete the approved or closed records
    def unlink(self):
        for rec in self:
            if rec.state not in ['draft', 'confirmed']:
                raise UserError(_("You can only delete a requisition in Draft or Pending Approval state."))
        return super(MislMoneyRequisition, self).unlink()


class MoneyRequisitionAdjustmentLine(models.Model):
    _name = 'money.requisition.adjustment.line'
    _description = 'Money Requisition Adjustment History Line'

    money_requisition_id = fields.Many2one('money.requisition', string='Money Requisition', ondelete='cascade')
    bill_id = fields.Many2one('account.move', string='Bill')
    adjusted_amount = fields.Monetary(string='Adjusted Amount')
    date = fields.Datetime(string='Date', default=fields.Datetime.now)
    reversal_date = fields.Datetime(string='Reversal Date', default=fields.Datetime.now)
    currency_id = fields.Many2one('res.currency', string='Currency', related='money_requisition_id.currency_id',
                                  store=True)
    payment_id = fields.Many2one('account.payment', string='Payment')

    is_reversal = fields.Boolean(string="Is Reversal", default=False)
    original_adjustment_id = fields.Many2one('money.requisition.adjustment.line', string="Original Adjustment")
    is_reversed = fields.Boolean(string="Is Reversed", default=False)


class InheritedProductServiceLine(models.Model):
    _inherit = 'requisition.product.service'
    # _description = 'Product Service Inherited Line'

    money_money_requisition_line_ids = fields.One2many('money.requisition.product.line', 'money_requisition_lines_id',
                                                       string='Requisition Lines',
                                                       help='Requisition Line Ids that belongs to a Store Requisition line')


class MoneyRequisitionProductLine(models.Model):
    _name = 'money.requisition.product.line'
    _description = 'Money Requisition Product Line'

    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True,
    )

    money_requisition_id = fields.Many2one('money.requisition', string='Money Requisition', ondelete='cascade')

    requisition_id = fields.Many2one('requisition.master', ondelete='cascade')
    money_requisition_lines_id = fields.Many2one('requisition.product.service', string='Purchase Requisition Ref',
                                                 domain="[('product_id', '=', product_id), ('requisition_type', '=', 'money'), ('requisition_id.state', 'in', ('approved', 'closed')), ('qty_in_hand', '>', 0)]")

    expense_configuration_id = fields.Many2one('expenses.config', string='Expense')
    product_id = fields.Many2one('product.product', 'Item',
                                 domain="['|', ('type', '=', 'consu'), ('type', '=', 'service')]", required=True)
    default_code = fields.Char(related='product_id.default_code', string="Internal Reference")
    product_qty = fields.Float('Requesting Quantity', digits='Product Unit of Measure', default=1, required=True)
    product_uom_id = fields.Many2one('uom.uom', string='UoM', required=True, default='Units')

    reason = fields.Char(string="Reason")
    purpose = fields.Char('Purpose')

    company_currency = fields.Many2one("res.currency", string='Currency', compute="_compute_company_currency",
                                       compute_sudo=True)
    price_unit = fields.Float('Unit Price')
    # money_amount = fields.Monetary('Requested Amount(Taka)', currency_field='company_currency',
    #                                default=0.0)
    price_subtotal = fields.Float(string="Subtotal", compute='_compute_price_subtotal', store=True)

    @api.onchange('product_id')
    def onchange_product_id(self):
        for rec in self:
            rec.product_uom_id = rec.product_id.uom_id.id if rec.product_id else False

    @api.depends('product_qty', 'price_unit')
    def _compute_price_subtotal(self):
        for mrl in self:
            mrl.price_subtotal = mrl.price_unit * mrl.product_qty

    @api.onchange('money_requisition_lines_id')
    def _onchange_money_requisition_lines_id(self):
        for line in self:
            if line.money_requisition_lines_id:
                # Auto-fetch the actual remaining qty
                line.product_id = line.money_requisition_lines_id.product_id
                line.product_uom_id = line.money_requisition_lines_id.product_uom_id
                line.reason = line.money_requisition_lines_id.reason
                line.purpose = line.money_requisition_lines_id.purpose

                already_requisitioned_qty = sum(
                    line.money_requisition_lines_id.money_money_requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state not in [
                            'cancel']).mapped('product_qty'))

                available_qty = line.money_requisition_lines_id.product_qty - already_requisitioned_qty
                if available_qty < 0:
                    available_qty = 0

                line.product_qty = available_qty

    @api.constrains('product_qty')
    def _check_product_qty_not_exceed(self):
        for line in self:
            if line.money_requisition_lines_id:
                already_requisitioned_qty = sum(
                    line.money_requisition_lines_id.money_money_requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state not in [
                            'cancel'] and l.id != line.id
                    ).mapped('product_qty'))

                available_qty = line.money_requisition_lines_id.product_qty - already_requisitioned_qty

                if line.product_qty > available_qty:
                    raise ValidationError(
                        _("You cannot request more than the available quantity (%.2f) for the selected requisition line!") % available_qty)

    @api.depends('company_id')
    def _compute_company_currency(self):
        for lead_money in self:
            if not lead_money.company_id:
                lead_money.company_currency = self.env.company.currency_id
            else:
                lead_money.company_currency = lead_money.company_id.currency_id


class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    money_requisition_count = fields.Integer(
        compute="_compute_money_requisition", string="No of Money Requisition"
    )

    # multiple pr to money req : to wizard view:
    def action_open_money_requisition_wizard(self):
        if not all(state == 'approved' for state in self.mapped('state')):
            raise UserError(_("You can create Money requisitions only for Approved Requisitions!"))
        else:
            """Opens the wizard to select approved requisitions"""
            return {
                'type': 'ir.actions.act_window',
                'name': 'Create Money Requisition',
                'res_model': 'multi.money.requisition.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_initiator_id': self.initiator_id,
                    'default_requisition_ids': self.ids,
                    'default_project_id': self[0].project_id.id if self and all(
                        req_id.project_id == self[0].project_id for req_id in self) else False,
                    'default_warehouse_id': self.warehouse_id,
                    'default_requesting_warehouse': self.requesting_warehouse,
                    'default_requisition_type': "money",
                }
            }

    # Smart Button Function: Trac Money Requisition For Pasha From Related PR
    def _compute_money_requisition(self):
        for requisition in self:
            requisition.money_requisition_count = self.env['money.requisition'].sudo().search_count([
                ('purchase_requisition_reference_ids', 'in', requisition.id)
            ])

    def action_track_mr_ref(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Money Requisitions',
            'view_mode': 'list,form',
            'res_model': 'money.requisition',
            'domain': [('purchase_requisition_reference_ids', 'in', self.id)],
            'context': "{'create': False}"
        }

    # inherited PR fromMR (Function to create : For Money Requisition Creation)

    def create_money_requisition(self):
        if not self.product_service_req_id:
            raise UserError(_("No requisition Lines Found!"))

        # if not self.purchase_requisition_ids:
        #     raise UserError(_("No linked Purchase Requisitions found to derive Company!"))

        money_requisition_model = self.env['money.requisition']

        remaining_qty_map = {}
        for line in self.product_service_req_id:
            total_requested_qty = sum(
                line.money_money_requisition_line_ids.filtered(
                    lambda l: l.requisition_id.state != 'cancel').mapped('product_qty'))
            remaining_qty = line.product_qty - total_requested_qty
            remaining_qty_map[line.id] = remaining_qty

        all_lines = []
        for line in self.product_service_req_id:
            remaining_qty = remaining_qty_map.get(line.id, 0)
            if remaining_qty > 0:
                all_lines.append({
                    'product_id': line.product_id.id,
                    'product_qty': remaining_qty,
                    'product_uom_id': line.product_uom_id.id,
                    'reason': line.reason,
                    'price_unit': line.unit_price,
                    'money_requisition_lines_id': line.id
                })

        if not all_lines:
            raise UserError(_("No remaining quantity is available for the selected requisition lines."))

        # Auto-derive PRs based on product lines or warehouse
        linked_prs = self.env['requisition.master'].search([
            ('warehouse_id', '=', self.warehouse_id.id),
            ('state', '=', 'approved'),
            ('requisition_type', '=', 'purchase'),
            ('id', '=', self.id)
        ])

        if not linked_prs:
            raise UserError(_("No approved Purchase Requisitions found for this warehouse."))

        money_requisition = money_requisition_model.create({
            # 'name': 'Money Requisition',
            'state': 'draft',
            'employee_id': self.employee_id.id,
            'company_id': linked_prs[0].company_id.id,
            'purchase_requisition_reference_ids': [(6, 0, linked_prs.ids)],
            'project_id': self.project_id.id if self.project_id else False,
            'product_service_money_req_ids': [(0, 0, line) for line in all_lines],
        })

        return {
            'type': 'ir.actions.act_window',
            # 'name': 'Money Requisition',
            'res_model': 'money.requisition',
            'view_mode': 'form',
            'res_id': money_requisition.id,
            'view_id': self.env.ref('misl_money_requisition.money_requisition_master_form').id,
            'domain': [('id', '=', money_requisition.id)],
            'target': 'main',
            # 'tag': 'reload'
        }


class InheritedHrEmployee(models.Model):
    _inherit = "hr.employee"
    # _description = "Inherited Hr Employee for Employee Charts of Account"
    employee_iou_account_id = fields.Many2one('account.account', string='Employee IOU Account')
    employee_iou_journal_id = fields.Many2one('account.journal',
                                              string='Employee IOU Journal', domain=[('is_local_purchase', '=', True)])


class InheritedHrEmployeePublic(models.Model):
    _inherit = "hr.employee.public"

    employee_iou_account_id = fields.Many2one('account.account', string='Employee IOU Account', readonly=True)
    employee_iou_journal_id = fields.Many2one('account.journal', string='Employee IOU Journal', readonly=True)


class InheritedPurchaseOrder(models.Model):
    _inherit = 'purchase.order'
    # _description = "Inherited Purchase Order for Money Requisition Reference"

    all_money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_all_money_requisitions_ids',
        store=False,
    )

    # domain = [('state', '=', 'disbursed')]

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        invoice_vals.update({
            'purchase_requisition_type': self.purchase_payment_type,
        })

        return invoice_vals

    @api.depends('requisition_master_ids')
    def _compute_all_money_requisitions_ids(self):
        for rec in self:
            if rec.requisition_master_ids:
                money_reqs = self.env['money.requisition'].search([
                    ('purchase_requisition_reference_ids', 'in', rec.requisition_master_ids.ids),
                    # ('state', '=', 'disbursed')
                ])
                rec.all_money_requisitions_ids = money_reqs
            else:
                rec.all_money_requisitions_ids = False
