from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime, date
from odoo.exceptions import UserError
import calendar
from datetime import timedelta


class BudgetPlanOtherCostWizard(models.TransientModel):
    _name = 'budget.plan.other.cost.wizard'
    _description = 'Plan Other Cost Consumption Wizard'

    budget_line_id = fields.Many2one('budget.other.cost.line', string='Cost Line', readonly=True)
    budget_id = fields.Many2one('budget.management', string='Budget', readonly=True)

    product_id = fields.Many2one('product.product', string='Cost Item', readonly=True)
    cost_type = fields.Many2one('budget.costing.type', string='Cost Type', readonly=True)
    account_id = fields.Many2one('account.account', string='Expense Account', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', readonly=True)
    unit_price = fields.Float(string='Cost Price', digits='Product Price')

    remaining_quantity = fields.Float(
        string='Remaining Quantity',
        compute='_compute_remaining_values'
    )
    remaining_unit_price = fields.Float(
        string='Remaining Unit Price',
        compute='_compute_remaining_values'
    )

    date_from = fields.Date(string='From Date', required=True)
    date_to = fields.Date(string='To Date', required=True)
    quantity = fields.Float(string='Planned Quantity', required=True, default=1.0)

    @api.depends('budget_line_id')
    def _compute_remaining_values(self):
        for wizard in self:
            if wizard.budget_line_id:
                total_planned_amount = sum(
                    wizard.budget_line_id.created_budgeted_line_ids.mapped('unit_price')
                )
                remaining_amount = wizard.budget_line_id.unit_price - total_planned_amount
                wizard.remaining_unit_price = remaining_amount
            else:
                wizard.remaining_unit_price = 0.0

    @api.constrains('date_from', 'date_to')
    def _check_same_month(self):
        for wizard in self:
            if wizard.date_from and wizard.date_to:
                if wizard.date_from.month != wizard.date_to.month or wizard.date_from.year != wizard.date_to.year:
                    raise UserError("The 'From Date' and 'To Date' must be in the same month and year.")

    import calendar
    from datetime import timedelta

    @api.model
    def default_get(self, fields_list):
        defaults = super(BudgetPlanOtherCostWizard, self).default_get(fields_list)

        budget_line_id = self.env.context.get('default_budget_line_id')
        if not budget_line_id:
            return defaults

        budget_line = self.env['budget.other.cost.line'].browse(budget_line_id)
        budget = budget_line.budget_id

        if budget_line.created_budgeted_line_ids:
            # Get last created line
            last_line = budget_line.created_budgeted_line_ids.sorted('date_to')[-1]
            last_date_to = last_line.date_to

            if not last_date_to:
                # fallback
                defaults['date_from'] = budget.date_from
                defaults['date_to'] = budget.date_to
                return defaults

            # Check if last_date_to is last day of its month
            last_day_of_month = calendar.monthrange(last_date_to.year, last_date_to.month)[1]
            is_last_day = last_date_to.day == last_day_of_month

            if is_last_day:
                # Move to next month
                next_month = (last_date_to.replace(day=1) + timedelta(days=32)).replace(day=1)
                defaults['date_from'] = next_month
                last_day_next_month = calendar.monthrange(next_month.year, next_month.month)[1]
                defaults['date_to'] = next_month.replace(day=last_day_next_month)
            else:
                # Pick next date
                next_date = last_date_to + timedelta(days=1)
                defaults['date_from'] = next_date
                last_day_next_date_month = calendar.monthrange(next_date.year, next_date.month)[1]
                defaults['date_to'] = next_date.replace(day=last_day_next_date_month)

        else:
            # No previous created lines
            if budget.date_from:
                defaults['date_from'] = budget.date_from
                last_day = calendar.monthrange(budget.date_from.year, budget.date_from.month)[1]
                defaults['date_to'] = budget.date_from.replace(day=last_day)
            elif budget.date_to:
                # fallback if only date_to exists
                defaults['date_from'] = budget.date_to
                last_day = calendar.monthrange(budget.date_to.year, budget.date_to.month)[1]
                defaults['date_to'] = budget.date_to.replace(day=last_day)

        return defaults

    def action_confirm_plan(self):
        self.ensure_one()
        if self.unit_price <= 0:
            raise UserError("Cost price must be greater than 0.")

        if self.unit_price > self.remaining_unit_price:
            raise UserError("Planned amount exceeds remaining available amount.")

        # ✅ Check for date overlaps
        overlapping_lines = self.budget_line_id.created_budgeted_line_ids.filtered(
            lambda l: (
                    (self.date_from <= l.date_to) and
                    (self.date_to >= l.date_from)
            )
        )
        if overlapping_lines:
            raise UserError(
                "Date range overlaps with existing planned lines. Please choose a non-overlapping period.")

        self.env['other.cost.budgeted.line'].create({
            'budget_id': self.budget_id.id,
            'product_id': self.product_id.id,
            'cost_type': self.cost_type.id,
            'account_id': self.account_id.id,
            'uom_id': self.uom_id.id,
            'unit_price': self.unit_price,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'quantity': self.quantity,
            'original_budget_other_cost_line_id': self.budget_line_id.id,
        })

        # return {
        #     'type': 'ir.actions.act_window',
        #     'res_model': 'budget.management',
        #     'res_id': self.budget_id.id,
        #     'view_mode': 'form',
        #     'target': 'current',
        #     'context': {
        #         'default_active_id': 'other_cost_budgeted_line_ids'
        #     },
        #
        # }

        return {'type': 'ir.actions.act_window_close'}


