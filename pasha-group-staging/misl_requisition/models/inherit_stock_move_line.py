from odoo import models, api
from odoo.exceptions import ValidationError


class InheritStockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    @api.onchange('qty_done')
    def _validate_done_quantity_on_save(self):
        for record in self:
            if record.product_uom_qty > record.qty_done:
                raise ValidationError(
                    f"Done Quantity ({record.qty_done:.5f}) cannot exceed the Requisition Quantity "
                    f"({record.product_uom_qty:.5f}) for product {record.product_id.display_name}."
                )
