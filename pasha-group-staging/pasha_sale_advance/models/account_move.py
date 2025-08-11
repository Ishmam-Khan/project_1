from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    sale_advance_id = fields.Many2one('pasha.advance.management', string='Sale Advance Reference')
    sale_advance_ids = fields.Many2many('pasha.advance.management', string='Sale Advance References')
    sale_order_id = fields.Many2one('sale.order', string='Sales Order')

    def button_adjust_advance(self):
        self.ensure_one()
        if not self.sale_advance_ids:
            raise UserError(_('No advance found!'))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Adjust Advance',
            'view_mode': 'form',
            'view_id': self.env.ref('pasha_sale_advance.advance_adjustment_wizard').id,
            'res_model': 'advance.adjustment.wizard',
            'target': 'new',
            'context': {'default_partner_id': self.partner_id.id, 'default_sale_order_id': self.sale_order_id.id},
        }

