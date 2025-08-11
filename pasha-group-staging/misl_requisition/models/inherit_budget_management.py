from odoo import models, fields, api
from odoo.exceptions import ValidationError


class InheritBudgetManagement(models.Model):
    _inherit = 'budget.raw.material.line'

    store_consumed_qty = fields.Float(string="Consumed SR Qty")

class InheritBudgetManagementOther(models.Model):
    _inherit = 'budget.other.product.line'

    store_consumed_qty = fields.Float(string="Consumed SR-Qty")