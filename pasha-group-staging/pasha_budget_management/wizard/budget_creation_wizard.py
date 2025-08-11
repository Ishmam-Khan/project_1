from odoo import models, fields, api, _
from odoo.exceptions import UserError

class BudgetCreationWizard(models.TransientModel):
    _name = 'budget.creation.wizard'
    _description = 'Budget Creation Wizard'

    parent_budget_id = fields.Many2one(
        'budget.management',
        string="Parent Budget"
    )
    budget_type = fields.Selection([
        ('project', 'Project Wise'),
        ('sale_order', 'Sales Order Wise'),
        ('product', 'Product Wise')
    ], string='Budget Type', required=True)

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        required=True
    )

    project_id = fields.Many2one(
        'project.project',
        string='Project'
    )

    product_id = fields.Many2one(
        'product.product',
        string='Product',
        domain="[('id', 'in', allowed_product_ids)]"
    )

    allowed_product_ids = fields.Many2many(
        'product.product',
        compute='_compute_allowed_products'
    )

    @api.depends('sale_order_id')
    def _compute_allowed_products(self):
        for wizard in self:
            wizard.allowed_product_ids = wizard.sale_order_id.order_line.mapped('product_id')

    def action_create_budget(self):
        self.ensure_one()
        budget_vals = {
            'sale_order_id': self.sale_order_id.id,
            'budget_type': self.budget_type,
            'date_from': fields.Date.today(),
            'date_to': self.sale_order_id.validity_date or fields.Date.add(fields.Date.today(), months=1),
        }

        if self.budget_type == 'project':
            if not self.project_id:
                raise UserError(_("Please select a project for project-wise budget"))
            budget_vals['project_id'] = self.project_id.id
        elif self.budget_type == 'product':
            if not self.product_id:
                raise UserError(_("Please select a product for product-wise budget"))
            budget_vals['product_id'] = self.product_id.id

        budget = self.env['budget.management'].create(budget_vals)

        # Auto-fill budget lines based on sale order
        if self.budget_type in ['sale_order', 'project']:
            budget._onchange_sale_order()
        elif self.budget_type == 'product':
            budget._onchange_product_id()

        budget._onchange_project_analytic_account()

        # Set merge relationships
        self.parent_budget_id.write({
            'merged_budget_ids': [(4, budget.id, 0)]
        })
        budget.write({
            'merged_from_budget_id': self.parent_budget_id.id
        })

        return {
            'name': _('Budget'),
            'type': 'ir.actions.act_window',
            'res_model': 'budget.management',
            'res_id': budget.id,
            'view_mode': 'form',
            'target': 'current',
        }