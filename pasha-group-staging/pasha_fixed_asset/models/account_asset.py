from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountAsset(models.Model):
    _inherit = 'account.asset'

    asset_user_id = fields.Many2one('hr.employee', string='Responsible User')
    asset_location_id = fields.Many2one('stock.warehouse', string='Asset Location')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity')

