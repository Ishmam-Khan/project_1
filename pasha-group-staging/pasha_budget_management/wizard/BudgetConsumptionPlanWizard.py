from odoo import models, fields, api
from datetime import datetime, date, timedelta
from odoo.tools import float_round


class BudgetConsumptionPlanWizard(models.TransientModel):
    _name = 'budget.consumption.plan.wizard'
    _description = 'Budget Consumption Planning Wizard'

    budget_id = fields.Many2one(
        'budget.management',
        string='Budget',
        default=lambda self: self.env.context.get('active_id')
    )
    prepare_raw_material = fields.Boolean(
        string='Prepare Raw Material Plan',
        default=True
    )
    prepare_cost_plan = fields.Boolean(
        string='Prepare Costs Consumption Plan',
        default=True
    )
    planning_period = fields.Selection([
        ('monthly', 'Monthly'),
        ('weekly', 'Weekly')],
        string='Planning Period',
        default='monthly',
        required=True
    )

    def action_prepare_consumption_plan(self):
        self.ensure_one()
        budget = self.budget_id

        if self.prepare_raw_material:
            self._prepare_raw_material_consumption(budget)

        if self.prepare_cost_plan:
            self._prepare_cost_consumption(budget)

        return {
            'type': 'ir.actions.act_window_close'
        }

    def _prepare_raw_material_consumption(self, budget):
        """Create raw material consumption lines with exact quantities"""
        budget.material_consumption_line_ids.unlink()

        if self.planning_period == 'monthly':
            periods = self._get_month_ranges(budget.date_from, budget.date_to)
        else:
            periods = self._get_week_ranges_respecting_months(budget.date_from, budget.date_to)

        period_count = len(periods)

        for line in budget.raw_material_line_ids:
            if line.is_section:
                continue

            total_qty = int(line.quantity)
            if period_count == 0:
                continue

            base_qty = total_qty // period_count
            remainder = total_qty % period_count

            quantities = [base_qty] * period_count
            for i in range(remainder):
                quantities[i] += 1

            for i, period in enumerate(periods):
                self.env['budget.material.consumption.line'].create({
                    'budget_id': budget.id,
                    'product_id': line.product_id.id,
                    'item_origin': line.item_origin,
                    'from_date': period['start'],
                    'to_date': period['end'],
                    'quantity': quantities[i],
                    'uom_id': line.uom_id.id,
                    'unit_price': line.unit_price,
                    'original_budget_raw_material_line_id': line.id,
                })

    def _prepare_cost_consumption(self, budget):
        """Create other cost budgeted lines with exact amounts"""
        budget.other_cost_budgeted_line_ids.unlink()

        if self.planning_period == 'monthly':
            periods = self._get_month_ranges(budget.date_from, budget.date_to)
        else:
            periods = self._get_week_ranges_respecting_months(budget.date_from, budget.date_to)

        period_count = len(periods)

        for line in budget.other_cost_line_ids:
            total_amount = int(line.subtotal)
            if period_count == 0:
                continue

            base_amount = total_amount // period_count
            remainder = total_amount % period_count

            amounts = [base_amount] * period_count
            for i in range(remainder):
                amounts[i] += 1

            for i, period in enumerate(periods):
                self.env['other.cost.budgeted.line'].create({
                    'budget_id': budget.id,
                    'product_id': line.product_id.id,
                    'cost_type': line.cost_type.id,
                    'account_id': line.account_id.id,
                    'date_from': period['start'],
                    'date_to': period['end'],
                    'quantity': line.quantity,
                    'uom_id': line.uom_id.id,
                    'unit_price': amounts[i] / line.quantity if line.quantity else 0,
                    'original_budget_other_cost_line_id': line.id,
                })

    def _get_month_ranges(self, start_date, end_date):
        """Generate month ranges between two dates"""
        months = []
        current_date = start_date

        while current_date <= end_date:
            if current_date.month == 12:
                next_month = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                next_month = current_date.replace(month=current_date.month + 1, day=1)

            month_end = min(next_month - timedelta(days=1), end_date)

            months.append({
                'start': current_date,
                'end': month_end
            })
            current_date = next_month

        return months

    def _get_week_ranges_respecting_months(self, start_date, end_date):
        """Generate weekly periods with remaining days merged into last week"""
        periods = []
        current_date = start_date

        while current_date <= end_date:
            # Get the last day of current month
            if current_date.month == 12:
                month_end = current_date.replace(year=current_date.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                month_end = current_date.replace(month=current_date.month + 1, day=1) - timedelta(days=1)

            month_end = min(month_end, end_date)

            # Calculate all full weeks in current month
            week_start = current_date
            remaining_days = (month_end - week_start).days + 1

            # Calculate number of full weeks (7 days each)
            full_weeks = remaining_days // 7

            # Create full weeks
            for week in range(full_weeks):
                week_end = week_start + timedelta(days=6)
                periods.append({
                    'start': week_start,
                    'end': week_end
                })
                week_start = week_end + timedelta(days=1)

            # Handle remaining days (merge with last week if < 7 days)
            if week_start <= month_end:
                if periods and periods[-1]['end'].month == month_end.month:
                    # Extend last week of this month to include remaining days
                    periods[-1]['end'] = month_end
                else:
                    # Create a new period for remaining days
                    periods.append({
                        'start': week_start,
                        'end': month_end
                    })

            # Move to first day of next month
            current_date = month_end + timedelta(days=1)

        return periods