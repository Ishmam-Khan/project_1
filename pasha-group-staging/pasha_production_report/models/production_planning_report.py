from odoo import models, fields, api
from collections import defaultdict
from datetime import datetime, timedelta


class ProductionPlanningReport(models.AbstractModel):
    _name = 'report.pasha_production_report.report_production_planning'
    _description = 'Production Planning Report'

    def _get_report_values(self, docids=None, data=None):
        # Get data from wizard
        wizard_data = data.get('wizard_data', {}) if data else {}
        plan_ids = data.get('plan_ids', [])
        product_ids = data.get('product_ids', [])
        date_from = data.get('date_from')
        date_to = data.get('date_to')

        # Flexible date filtering: apply if either date_from or date_to is set, using 'date' field
        plan_domain = []
        if date_from:
            plan_domain.append(('date', '>=', date_from))
        if date_to:
            plan_domain.append(('date', '<=', date_to))
        if plan_ids:
            plan_domain.append(('id', 'in', plan_ids))
        plans = self.env['so.production.planning'].search(plan_domain)
        plan_ids = plans.ids

        # Prepare report data
        report_data = self._prepare_report_data(
            plan_ids=plan_ids,
            product_ids=product_ids,
            date_from=date_from,
            date_to=date_to
        )

        return {
            'docs': self.env['so.production.planning'].browse(plan_ids),
            'report_data': report_data,
            'current_date': fields.Date.context_today(self),
            'wizard_data': wizard_data
        }

    def _prepare_report_data(self, plan_ids, product_ids, date_from, date_to):
        plans = []
        for plan in self.env['so.production.planning'].browse(plan_ids):
            plan_data = {
                'name': plan.name,
                'date': plan.date,
                'sale_order': plan.sale_order_id.name,
                'lines': self._get_plan_lines(
                    plan=plan,
                    product_ids=product_ids,
                    date_from=date_from,
                    date_to=date_to
                )
            }
            plans.append(plan_data)
        return plans

    def _get_plan_lines(self, plan, product_ids, date_from, date_to):
        lines = []
        mo_domain = [
            ('so_planning_id', '=', plan.id),
            ('state', '=', 'done')
        ]

        if date_from and date_to:
            mo_domain += [
                ('date_start', '>=', date_from),
                ('date_finished', '<=', date_to)
            ]

        mos = self.env['mrp.production'].search(mo_domain)

        for product in plan.planned_product_ids.product_id:
            if product_ids and product.id not in product_ids:
                continue

            line_data = {
                'product': product.name,
                'target': sum(plan.planning_line_ids.filtered(
                    lambda l: l.product_id == product
                ).mapped('target_quantity')),
                'completed': sum(mos.filtered(
                    lambda m: m.product_id == product
                ).mapped('product_qty'))
            }
            line_data['remaining'] = line_data['target'] - line_data['completed']
            lines.append(line_data)

        return lines