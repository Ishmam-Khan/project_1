from odoo import fields, models, api, _


class InheritStockMove(models.Model):
    _inherit = 'stock.move'

    remarks = fields.Text(string="Remarks")
