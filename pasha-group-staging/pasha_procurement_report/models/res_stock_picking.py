from odoo import api, fields, models


class PickingExt(models.Model):
    _inherit = "stock.picking"

    @api.depends("group_id")
    def get_currency(self):
        self.ensure_one()
        po_obj = self.env["purchase.order"].search(
            [("name", "ilike", self.group_id.name)]
        )
        return po_obj.currency_id.name
