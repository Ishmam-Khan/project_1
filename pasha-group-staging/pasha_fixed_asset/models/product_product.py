from odoo import models, fields, api, _


class ProductProduct(models.Model):
    _inherit = 'product.product'

    asset_ids = fields.One2many('account.asset', 'product_id', string='Assets')
    asset_count = fields.Integer(compute='_compute_asset_count', store=True)

    @api.depends('asset_ids')
    def _compute_asset_count(self):
        for product in self:
            product.asset_count = len(product.asset_ids) if product.asset_ids else 0

    def action_view_assets(self):
        self.ensure_one()
        return {
            'name': 'Assets',
            'view_type': 'form',
            'view_mode': 'list,form',
            'res_model': 'account.asset',
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', self.asset_ids.ids)],
            'context': {'create': False, 'delete': False},
        }


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    asset_count = fields.Integer(string='Asset Count', compute='_compute_asset_count')

    def _compute_asset_count(self):
        for record in self:
            variant_ids = record.product_variant_ids.ids
            if variant_ids:
                assets = self.env['account.asset'].sudo().search([
                    ('product_id', 'in', variant_ids)
                ])
                record.asset_count = len(assets)
            else:
                record.asset_count = 0

    def action_view_assets(self):
        variant_ids = self.product_variant_ids.ids
        assets = self.env['account.asset'].sudo().search([('product_id', 'in', variant_ids)])
        return {
            'name': 'Assets',
            'view_type': 'form',
            'view_mode': 'list,form',
            'res_model': 'account.asset',
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', assets.ids)],
            'context': {'create': False, 'delete': False},
        }

