from odoo import models, fields, api, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    advance_ids = fields.One2many('pasha.advance.management', 'sale_order_id', string='Advance Payments')
    advance_count = fields.Integer(compute='_compute_advance_count', string='Advance Payments (Total)', store=True)
    total_advance = fields.Float(compute='_compute_total_advance', string='Total Advance', store=True)

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        if self.advance_ids:
            invoice_vals.update({
                'sale_advance_ids': [(6, 0, self.advance_ids.ids)],
                'sale_order_id': self.id
            })
        return invoice_vals

    @api.depends('advance_ids.advance_amount', 'advance_ids.state')
    def _compute_total_advance(self):
        for order in self:
            order.total_advance = sum(order.advance_ids.filtered(lambda a: a.state in ['post', 'adjusted']).mapped('advance_amount')) if order.advance_ids else 0

    @api.depends('advance_ids')
    def _compute_advance_count(self):
        for order in self:
            order.advance_count = len(order.advance_ids) if order.advance_ids else 0

    def button_create_advance_payment(self):
        self.ensure_one()
        return {
            'name': _('Advance Payment'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'pasha.advance.management',
            'target': 'current',
            'context': {
                'default_sale_order_id': self.id,
                'default_partner_id': self.partner_id.id,
                'default_date_of_advance': fields.Date.context_today(self),
            }
        }

    def action_view_advance_payments(self):
        self.ensure_one()
        return {
            'name': _('Advance Payments'),
            'type': 'ir.actions.act_window',
            'view_mode': 'list,form',
            'res_model': 'pasha.advance.management',
            'domain': [('sale_order_id', '=', self.id)],
            'target': 'current',
        }
