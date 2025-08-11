from odoo import models, fields, api, _
from odoo.exceptions import UserError

class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    scrap_location_id = fields.Many2one(
        'stock.location', 'Scrap Location',
        check_company=True)

    @api.model_create_multi
    def create(self, vals_list):
        warehouses = super().create(vals_list)
        warehouses._create_scrap_location()
        return warehouses

    def _create_scrap_location(self):
        for warehouse in self:
            if not warehouse.scrap_location_id:
                scrap_location = self.env['stock.location'].create({
                    'name': _('Scrap'),
                    'usage': 'internal',
                    'location_id': warehouse.view_location_id.id,
                    'company_id': warehouse.company_id.id,
                    'scrap_location': True,
                })
                warehouse.scrap_location_id = scrap_location.id
        return True

