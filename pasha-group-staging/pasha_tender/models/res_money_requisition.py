from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class InheritPurchaseOrder(models.Model):
    _inherit = 'money.requisition'

    tender_ids = fields.Many2many('tender.floating', string='Tender Floating')


class PurchaseOrderLineExt(models.Model):
    _inherit = 'money.requisition.product.line'

    tender_ids = fields.Many2many('tender.floating', string='Tender Floating')
