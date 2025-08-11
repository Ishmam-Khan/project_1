from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime, date, timedelta
from odoo.exceptions import UserError
import calendar


class PlanRawMaterialConsumptionWizard(models.TransientModel):
    _name = 'plan.raw.material.consumption.wizard'
    _description = 'Plan Raw Material Consumption Wizard'

    budget_line_id = fields.Many2one('budget.raw.material.line', string='Raw Material Line', readonly=True)
    budget_id = fields.Many2one('budget.management', string='Budget', readonly=True)

    product_id = fields.Many2one('product.product', string='Material Item', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', readonly=True)
    unit_price = fields.Float(string='Cost Price', digits='Product Price')
    quantity = fields.Float(string='Planned Quantity', required=True, default=1.0)
    item_origin = fields.Selection(
        [('local', 'Local'), ('foreign', 'Foreign')],
        string='Item Origin',
        readonly=True
    )

    remaining_quantity = fields.Float(
        string='Remaining Quantity',
        compute='_compute_remaining_values'
    )

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)

    @api.depends('budget_line_id')
    def _compute_remaining_values(self):
        for wizard in self:
            if wizard.budget_line_id:
                total_planned_qty = sum(wizard.budget_line_id.created_budgeted_line_ids.mapped('quantity'))

                remaining_qty = wizard.budget_line_id.quantity - total_planned_qty

                wizard.remaining_quantity = remaining_qty
            else:
                wizard.remaining_quantity = 0.0

    @api.constrains('from_date', 'to_date')
    def _check_same_month(self):
        for wizard in self:
            if wizard.from_date and wizard.to_date:
                if wizard.from_date.month != wizard.to_date.month or wizard.from_date.year != wizard.to_date.year:
                    raise UserError("The 'From Date' and 'To Date' must be in the same month and year.")

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)

        budget_line_id = self.env.context.get('default_budget_line_id')
        if not budget_line_id:
            return defaults

        budget_line = self.env['budget.raw.material.line'].browse(budget_line_id)
        budget = budget_line.budget_id

        if budget_line.created_budgeted_line_ids:
            last_line = budget_line.created_budgeted_line_ids.sorted('to_date')[-1]
            last_date_to = last_line.to_date

            if not last_date_to:
                # fallback
                defaults['from_date'] = budget.date_from
                defaults['to_date'] = budget.date_to
                return defaults

            # Check if last_date_to is last day of its month
            last_day_of_month = calendar.monthrange(last_date_to.year, last_date_to.month)[1]
            is_last_day = last_date_to.day == last_day_of_month

            if is_last_day:
                # Next month start
                next_month = (last_date_to.replace(day=1) + timedelta(days=32)).replace(day=1)
                defaults['from_date'] = next_month
                last_day_next_month = calendar.monthrange(next_month.year, next_month.month)[1]
                defaults['to_date'] = next_month.replace(day=last_day_next_month)
            else:
                # Just next date
                next_date = last_date_to + timedelta(days=1)
                defaults['from_date'] = next_date
                last_day_next_date_month = calendar.monthrange(next_date.year, next_date.month)[1]
                defaults['to_date'] = next_date.replace(day=last_day_next_date_month)
        else:
            # No previous created lines
            if budget.date_from:
                defaults['from_date'] = budget.date_from
                last_day = calendar.monthrange(budget.date_from.year, budget.date_from.month)[1]
                defaults['to_date'] = budget.date_from.replace(day=last_day)
            elif budget.date_to:
                defaults['from_date'] = budget.date_to
                last_day = calendar.monthrange(budget.date_to.year, budget.date_to.month)[1]
                defaults['to_date'] = budget.date_to.replace(day=last_day)

        return defaults

    def action_confirm_consumption_plan(self):
        self.ensure_one()

        if not self.budget_id:
            raise UserError("Budget is required.")

        if self.quantity <= 0:
            raise UserError("Quantity must be greater than zero.")


        if self.quantity > self.remaining_quantity:
            raise UserError("Planned quantity exceeds remaining available quantity.")

        # ✅ Check for date overlaps
        overlapping_lines = self.budget_line_id.created_budgeted_line_ids.filtered(
            lambda l: (
                    (self.from_date <= l.to_date) and
                    (self.to_date >= l.from_date)
            )
        )
        if overlapping_lines:
            raise UserError("Date range overlaps with existing planned lines. Please choose a non-overlapping period.")

        self.env['budget.material.consumption.line'].create({
            'budget_id': self.budget_id.id,
            'product_id': self.product_id.id,
            'uom_id': self.uom_id.id,
            'unit_price': self.unit_price,
            'item_origin': self.item_origin,
            'quantity': self.quantity,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'original_budget_raw_material_line_id': self.budget_line_id.id,
        })

        # return {
        #     'type': 'ir.actions.act_window',
        #     'res_model': 'budget.management',
        #     'res_id': self.budget_id.id,
        #     'view_mode': 'form',
        #     'target': 'current',
        #     'context': {
        #         'default_active_tab': 'material_consumption_line_ids'
        #     }
        # }
        return {'type': 'ir.actions.act_window_close'}

