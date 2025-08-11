from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class StockQuant(models.Model):
    _inherit = "stock.quant"

    @api.constrains("quantity")
    def _prevent_negative_inventory(self):
        out_of_stock_products = self.filtered(
            lambda q: q.quantity < 0.0 and q.location_id.usage == "internal"
        )

        if out_of_stock_products:
            raise ValidationError(
                _(
                    f"The following products are out of stock: {', '.join(out_of_stock_products.mapped('product_id.display_name'))}"
                )
            )