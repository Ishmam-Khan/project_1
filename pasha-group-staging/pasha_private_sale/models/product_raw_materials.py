from odoo import models, fields, api


class ProductRawMaterial(models.Model):
    _name = 'product.raw.material'
    _description = 'Raw Material Line'

    product_tmpl_id = fields.Many2one(
        'product.template', string="Product Template",
        required=True, ondelete='cascade'
    )

    product_id = fields.Many2one(
        'product.product', string="Raw Material",
        required=True
    )
    row_material_type = fields.Selection(
        [('Incoming', 'Incoming'), ('Outgoing', 'Outgoing')],
        string="Material Type")

    quantity = fields.Integer(string="Quantity", default=1)

    # Auto-related UoM from selected product
    # uom_id = fields.Many2one(
    #     'uom.uom', string="Unit of Measure",
    #     related='product_id.uom_id',
    #     readonly=True,
    #     store=True)

    raw_material_description = fields.Html(string="Description")
