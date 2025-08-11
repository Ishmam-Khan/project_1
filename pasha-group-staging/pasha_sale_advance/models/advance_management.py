from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AdvanceManagement(models.Model):
    _name = 'pasha.advance.management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Advance Management'

    def _get_default_account(self):
        return self.env.company.advance_account_id

    name = fields.Char(string='Name', readonly=True, default='New', copy=False)
    partner_id = fields.Many2one('res.partner', string='Customer')
    sale_order_id = fields.Many2one('sale.order', string='Sale Order')
    sale_order_total = fields.Float(string='Sale Order Total', readonly=True, store=True)
    account_id = fields.Many2one('account.account', string="Account", tracking=True, default=_get_default_account,
                                 domain="[('account_type', '=', 'liability_payable')]")
    journal_id = fields.Many2one('account.journal', string="Payment Journal", tracking=True,
                                 domain="[('type', 'in', ['cash', 'bank'])]")
    date_of_advance = fields.Date(string="Date of Advance", default=fields.Date.context_today)
    state = fields.Selection([('draft', 'Draft'), ('approved', 'Approved'), ('post', 'Posted'), ('adjusted', 'Adjusted'), ('cancel', 'Cancel')],
                             string='Status', readonly=True, default='draft', tracking=True)
    note = fields.Text(string="Remarks/Notes")
    advance_amount = fields.Float(string="Advance Amount", required=True)
    adjusted_amount = fields.Float(string="Adjusted Amount")
    account_move_id = fields.Many2one('account.move', string='Journal Entries')
    advance_adjustment_history_line_ids = fields.One2many('advance.adjustment.history', 'advance_id',
                                                          string='Advance Adjustment History')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, tracking=True)

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        for rec in self:
            if rec.sale_order_id:
                rec.sale_order_total = rec.sale_order_id.amount_total

    @api.constrains('advance_amount', 'sale_order_id')
    def _check_total_advance_does_not_exceed_so_total(self):
        for rec in self:
            if rec.sale_order_id:
                valid_advances = rec.sale_order_id.advance_ids.filtered(lambda a: a.state == 'post')
                total_advances = sum(valid_advances.mapped('advance_amount'))
                if total_advances > rec.sale_order_id.amount_total:
                    raise UserError(_(
                        "Total advance amount (%.2f) cannot exceed the sale order total (%.2f)."
                    ) % (total_advances, rec.sale_order_id.amount_total))

    def action_view_account_move(self):
        self.ensure_one()
        return {
            'name': _('Journal Items'),
            'view_mode': 'list,form',
            'res_model': 'account.move',
            'type': 'ir.actions.act_window',
            'domain': [('id', '=', self.account_move_id.id)],
            'context': {'create': False, 'delete': False},
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                vals['name'] = self.env['ir.sequence'].next_by_code('advance.payment.sale')
        return super(AdvanceManagement, self).create(vals_list)

    def button_approve_advance(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'approved'

    def button_post_journal_entry(self):
        self.ensure_one()

        if not self.journal_id or not self.account_id:
            raise UserError(_("Please select a payment journal and an account!"))

        if not self.advance_amount:
            raise UserError(_("Please enter an advance amount!"))

        move = self.env['account.move'].sudo().create({
            'ref': self.name,
            'date': self.date_of_advance,
            'journal_id': self.journal_id.id,
            'sale_advance_id': self.id,
            'line_ids': [
                (0, 0, {
                    'account_id': self.journal_id.default_account_id.id,
                    'name': self.name,
                    'debit': self.advance_amount,
                    'credit': 0.0,
                }),
                (0, 0, {
                    'account_id': self.account_id.id,
                    'name': self.name,
                    'debit': 0.0,
                    'credit': self.advance_amount,
                }),
            ],
        })

        move.action_post()
        self.account_move_id = move.id
        self.state = 'post'

    def button_cancel_advance(self):
        for rec in self:
            rec.state = 'cancel'



class AdvanceAdjustmentHistory(models.Model):
    _name = 'advance.adjustment.history'
    _description = 'Advance Adjustment History'

    advance_id = fields.Many2one('pasha.advance.management', string='Advance Reference')
    adjustment_date = fields.Date(string='Adjustment Date')
    adjustment_amount = fields.Float(string='Adjustment Amount')
    invoice_id = fields.Many2one('account.move', string='Invoice')
    sale_order_id = fields.Many2one('sale.order', string='Sales Order')