from odoo import models, fields, _

class BudgetCostingType(models.Model):
    _name = 'budget.costing.type'
    _description = 'Budget Costing Type'
    _order = 'name'

    name = fields.Char(required=True)
    description = fields.Text()
    active = fields.Boolean(default=True)
    # default_account_id = fields.Many2one(
    #     'account.account',
    #     string='Default Account',
    #     domain=[('deprecated', '=', False)],
    #     help='Default GL account for this budget.costing type.'
    # )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company
    )

    _sql_constraints = [
        ('name_unique', 'unique(name, company_id)', 'The name must be unique per company.')
    ]

    _check_company_auto = True  # Enforces automatic multi-company check on default_account_id
