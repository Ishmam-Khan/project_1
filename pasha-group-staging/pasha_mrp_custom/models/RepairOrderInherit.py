from odoo import models, fields, api

# Add to repair.order model
class RepairOrder(models.Model):
    _inherit = 'repair.order'

    production_id = fields.Many2one(
        'mrp.production',
        string='Manufacturing Order',
        readonly=True
    )