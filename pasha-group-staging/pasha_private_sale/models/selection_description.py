from odoo import fields, models, api


class QuotSelectionDescription(models.Model):
    _name = 'quotation.selection.description'
    _description = 'Quotation Selection Description'

    sale_order_id = fields.Many2one('sale.order', string='Sale Order')
    part_section = fields.Selection([
        ('Part-A', 'Part-A'),
        ('Part-B', 'Part-B'),
        ('Part-C', 'Part-C'),
        ('Part-D', 'Part-D'),
    ], string='Quotation Section', required=True)
    description = fields.Char('Description', required=True)

    #     sale_order_id and part_section combination needs to be unique
    _sql_constraints = [
        (
            'uniq_sale_order_section',
            'unique(sale_order_id, part_section)',
            'Each Quotation Section must be unique per Sale Order!'
        ),
    ]
