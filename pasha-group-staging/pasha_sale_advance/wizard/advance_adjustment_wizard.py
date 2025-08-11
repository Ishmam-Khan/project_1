from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AdvanceAdjustmentWizard(models.TransientModel):
    _name = 'advance.adjustment.wizard'
    _description = 'Advance Adjustment Wizard'

    sale_order_id = fields.Many2one('sale.order', string='Sales Order')
    advance_ids = fields.Many2many('pasha.advance.management', string='Advance References', required=True)
    partner_id = fields.Many2one('res.partner', string='Customer')
    advance_amount = fields.Float(string="Advance Amount", compute='_compute_advance_amount')
    invoice_id = fields.Many2one('account.move', string='Invoice', default=lambda self: self.env.context.get('active_id'))
    invoice_remaining = fields.Float(string='Remaining Balance', compute='_compute_invoice_remaining')
    adjustment_date = fields.Date(string='Adjustment Date', default=fields.Date.context_today)

    @api.depends('invoice_id')
    def _compute_invoice_remaining(self):
        for wizard in self:
            wizard.invoice_remaining = wizard.invoice_id.amount_residual if wizard.invoice_id else 0

    @api.model
    def default_get(self, fields_list):
        res = super(AdvanceAdjustmentWizard, self).default_get(fields_list)
        res['partner_id'] = self.env.context.get('default_partner_id')
        return res

    @api.depends('advance_ids.advance_amount')
    def _compute_advance_amount(self):
        for wizard in self:
            wizard.advance_amount = sum(wizard.advance_ids.mapped('advance_amount')) if wizard.advance_ids else 0

    def button_adjust_advance(self):
        move_lines = self.env['account.move.line']

        for advance in self.advance_ids:
            advance_line = advance.account_move_id.line_ids.filtered(lambda line:
                                                                     line.account_id.account_type == 'liability_payable')
            if not advance_line:
                raise UserError(_('No payable line found for advance %s') % advance.name)

            move_lines += advance_line


        invoice_lines = self.invoice_id.line_ids.filtered(lambda line:
                                                          line.account_id == self.partner_id.property_account_receivable_id and
                                                          not line.reconciled)
        if not invoice_lines:
            raise UserError(_('No receivable line found on the invoice.'))

        move_lines += invoice_lines

        wizard = self.env['account.reconcile.wizard'].with_context(
            active_model='account.move.line',
            active_ids=move_lines.ids,
        ).new({
            'allow_partials': True,
            'date': self.adjustment_date,
        })
        wizard.reconcile()

        for advance in self.advance_ids:
            self.env['advance.adjustment.history'].create({
                'advance_id': advance.id,
                'adjustment_date': self.adjustment_date,
                'adjustment_amount': advance.advance_amount,
                'invoice_id': self.invoice_id.id,
                'sale_order_id': advance.sale_order_id.id,
            })
            advance.adjusted_amount += advance.advance_amount
            advance.state = 'adjusted'



