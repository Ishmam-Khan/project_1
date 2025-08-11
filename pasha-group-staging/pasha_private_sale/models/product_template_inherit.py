from odoo import fields, models, api


class ProductTemplateInherit(models.Model):
    _inherit = 'product.template'

    technical_description = fields.Html(string="Technical Description")
    raw_material_ids = fields.One2many(
        'product.raw.material',
        'product_tmpl_id',
        string='Raw Materials'
    )


class ProductProduct(models.Model):
    _inherit = 'product.product'

    technical_description = fields.Html(
        related='product_tmpl_id.technical_description',
        store=True,
        readonly=False
    )

    raw_material_ids = fields.One2many(
        related='product_tmpl_id.raw_material_ids',
        readonly=True,
        string='Raw Materials'
    )
