from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    remarks = fields.Text(string="Remarks", readonly=True)

    def action_confirm(self):
        res = super(SaleOrder, self).action_confirm()
        for order in self:
            current_user = self.env.user.name
            order.remarks = f"Sale order confirmed by {current_user}"
        return res

