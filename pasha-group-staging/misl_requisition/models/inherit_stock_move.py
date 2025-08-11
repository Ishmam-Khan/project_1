from odoo import models, fields, api
from odoo.exceptions import ValidationError


class StockMove(models.Model):
    _inherit = 'stock.move'

    requisition_line_id = fields.Many2one('requisition.product.service', string='Requisition Line No')

    # @api.constrains('quantity')
    # def _check_quantity_done(self):
    #     for record in self:
    #         if record.quantity > record.product_uom_qty:
    #             raise ValidationError(
    #                 f"Done Quantity ({record.quantity}) cannot exceed the Demand Quantity "
    #             )
