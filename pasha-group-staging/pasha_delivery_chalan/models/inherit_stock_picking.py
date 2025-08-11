from odoo import fields, models, api, _


class InheritStockPicking(models.Model):
    _inherit = 'stock.picking'

    truck_no = fields.Char("Truck No")
    lc_no = fields.Char("L/C No.")
    remarks = fields.Text(string="Remarks")