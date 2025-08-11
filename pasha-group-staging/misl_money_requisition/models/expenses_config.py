from odoo import fields, models


class ExpenseConfig(models.Model):

    _name = 'expenses.config'
    # _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _description = 'This model is used for configuring expense types for related account.'

    name = fields.Char(string='Name')
    expense_type = fields.Selection([
        ('periodic', 'Periodic'),
        ('required', 'Required'),
        ('exceptional', 'Exceptional'),
    ], default='periodic', string='Expense Type')
    active = fields.Boolean(string='active', default=True)
