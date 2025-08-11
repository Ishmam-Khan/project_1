from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    type_custom = fields.Selection([
        ('farmer', 'Farmer'),
        ('society_manager', 'Society Manager')
    ], string='Type')
