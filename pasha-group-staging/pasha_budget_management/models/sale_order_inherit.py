from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    budget_ids = fields.One2many(
        'budget.management',
        'sale_order_id',
        string='Budgets'
    )

    budget_count = fields.Integer(
        string='Budget Count',
        compute='_compute_budget_count'
    )

    costing_count = fields.Integer(
        string='Costing Count',
        compute='_compute_costing_count'
    )

    def _compute_budget_count(self):
        for order in self:
            order.budget_count = len(order.budget_ids.filtered(lambda b: b.budget_type == 'project'))

    def _compute_costing_count(self):
        for order in self:
            order.costing_count = len(order.budget_ids.filtered(lambda b: b.budget_type == 'product'))

    def action_view_budgets(self):
        self.ensure_one()
        budgets = self.budget_ids.filtered(lambda b: b.budget_type == 'project')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Budgets'),
            'res_model': 'budget.management',
            'view_mode': 'list,form',
            'domain': [('id', 'in', budgets.ids)],
            'context': {
                'default_sale_order_id': self.id,
                'default_project_id': self.project_id.id if self.project_id else False,
            }
        }

    def action_view_costings(self):
        self.ensure_one()
        costings = self.budget_ids.filtered(lambda b: b.budget_type == 'product')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Costings'),
            'res_model': 'budget.management',
            'view_mode': 'list,form',
            'domain': [('id', 'in', costings.ids)],
            'context': {
                'default_sale_order_id': self.id,
                'default_project_id': self.project_id.id if self.project_id else False,
            }
        }

    def action_create_budget(self):
        self.ensure_one()

        for rec in self:
            current_stage = rec.sales_stage_id
            next_stage = rec.env['sales.stage'].search([
                ('is_costing', '=', True),
            ], order='sequence', limit=1)

            if next_stage and rec.env.user in current_stage.user_ids:
                rec.sales_stage_id = next_stage.id
                rec.is_initial_stage = False
            elif next_stage and rec.env.user not in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")

        budget_vals = {
            'sale_order_id': self.id,
            'budget_type': 'project',
            'date_from': fields.Date.today(),
            'date_to': self.validity_date or fields.Date.add(fields.Date.today(), months=1),
            'project_id': self.project_id.id,
        }

        budget = self.env['budget.management'].create(budget_vals)

        budget._onchange_project_analytic_account()
        budget._onchange_sale_order()
        budget.action_confirm()

        main_budget = budget

        for line in main_budget.finish_product_line_ids:
            product_budget_vals = {
                'sale_order_id': self.id,
                'budget_type': 'product',
                'date_from': fields.Date.today(),
                'date_to': self.validity_date or fields.Date.add(fields.Date.today(), months=1),
                'project_id': self.project_id.id,
                'product_id': line.product_id.id,
                'merged_from_budget_id': main_budget.id,
            }

            product_budget = self.env['budget.management'].create(product_budget_vals)
            product_budget._onchange_project_analytic_account()
            product_budget._onchange_product_id()

            main_budget.write({
                'merged_budget_ids': [(4, product_budget.id, 0)]
            })

        main_budget._onchange_sale_order()

        return {
            'name': _('Budget'),
            'type': 'ir.actions.act_window',
            'res_model': 'budget.management',
            'res_id': budget.id,
            'view_mode': 'form',
            'target': 'current',
        }
