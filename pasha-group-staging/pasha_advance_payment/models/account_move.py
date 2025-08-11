from odoo import models, fields, api, _


class AccountMove(models.Model):
    _inherit = 'account.move'

    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order Reference')

    def action_register_payment(self):
        result = super().action_register_payment()

        result['context']['default_purchase_order_id'] = self.purchase_order_id.id if self.purchase_order_id else False
        result['context']['default_vendor_bill_id'] = self.id if self.move_type == 'in_invoice' else False

        return result

