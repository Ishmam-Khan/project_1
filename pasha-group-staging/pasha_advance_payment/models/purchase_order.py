from odoo import models, fields, api, _


class InheritPurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    advance_payment_ids = fields.One2many('account.payment', 'purchase_order_id', string='Advance Payments')
    total_po_payment = fields.Float(compute='_compute_total_po_payment', string='Total Payment')
    payment_count = fields.Integer(compute='_compute_payment_count', string='Payment Count')
    payment_status = fields.Selection([('paid', 'Fully Paid'), ('not_paid', 'Not Paid'), ('partial', 'Partially Paid')],
                                      string='Payment Status', default='not_paid', compute='_compute_payment_status')

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        invoice_vals.update({
            'purchase_order_id': self.id,
        })

        return invoice_vals

    def _compute_payment_status(self):
        for order in self:
            if order.total_po_payment >= order.amount_total:
                order.payment_status = 'paid'
            elif 0 < order.total_po_payment < order.amount_total:
                order.payment_status = 'partial'
            else:
                order.payment_status = 'not_paid'

    def _compute_payment_count(self):
        for order in self:
            payments = self.env['account.payment'].search([('purchase_order_id', '=', order.id)])
            order.payment_count = len(payments) if payments else 0

    def _compute_total_po_payment(self):
        for order in self:
            payments = self.env['account.payment'].search([('purchase_order_id', '=', order.id), ('state', '=', 'paid')])
            if payments:
                order.total_po_payment = sum(payments.mapped('amount'))
            else:
                order.total_po_payment = 0

    def button_create_advance_payment(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Advance Payment',
            'view_mode': 'form',
            'res_model': 'account.payment',
            'target': 'current',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_amount': self.amount_total,
                'default_currency_id': self.currency_id.id,
                'default_company_id': self.company_id.id,
                'default_payment_type': 'outbound',
                'default_partner_type': 'supplier',
                'default_purchase_order_id': self.id
            }
        }

    def button_view_payments(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Payments',
            'view_mode': 'list,form',
            'res_model': 'account.payment',
            'target': 'current',
            'domain': [('purchase_order_id', '=', self.id)]
        }
