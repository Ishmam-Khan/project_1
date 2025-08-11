from datetime import datetime, time

from odoo import models, fields


class ProductionPlanningReport(models.AbstractModel):
    _name = 'report.pasha_production_report.report_daily_production'
    _description = 'Production Planning Report'

    def _get_report_values(self, docids=None, data=None):
        # Get data from wizard
        wizard_data = data.get('wizard_data', {}) if data else {}
        plan_ids = data.get('plan_ids', [])
        product_ids = data.get('product_ids', [])
        # Convert string dates to date objects
        date_from = fields.Date.to_date(data.get('date_from')) if data.get('date_from') else None
        date_to = fields.Date.to_date(data.get('date_to')) if data.get('date_to') else None

        # Get plans either from wizard selection or all visible
        if not plan_ids:
            plan_ids = self.env['so.production.planning'].search([]).ids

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
            'wizard_data': wizard_data,
        }

    def _prepare_report_data(self, plan_ids, product_ids, date_from, date_to):

        plans = []
        for plan in self.env['so.production.planning'].browse(plan_ids):
            plan_data = {
                'name': plan.name,
                'date': plan.date,
                'sale_order': plan.sale_order_id.name,
                'lines': self._get_daily_lines(
                    plan=plan,
                    product_ids=product_ids,
                    date_from=date_from,
                    date_to=date_to
                )
            }
            plans.append(plan_data)
        return plans

    def _get_daily_lines(self, plan, product_ids, date_from, date_to):
        lines = []
        mo_domain = [
            ('so_planning_id', '=', plan.id),
            ('state', '=', 'done'),
        ]
        if product_ids:
            mo_domain += [
                ('product_id', '=', product_ids )
            ]

        if date_from and date_to:
            date_from_dt = datetime.combine(date_from, time.min)
            date_to_dt = datetime.combine(date_to, time.max)
            # mo_domain += [
            #     ('date_start', '>=', date_from_dt),
            #     ('date_start', '<=', date_to_dt)
            # ]

        mos = self.env['mrp.production'].search(mo_domain)

        for mo in mos:
            for daily_line in mo.daily_production_ids:
                if date_from and daily_line.date < date_from:
                    continue
                if date_to and daily_line.date > date_to:
                    continue
                line = {
                    'mrp': mo.name,
                    'date': daily_line.date,
                    'quantity': daily_line.quantity,
                    'remarks': daily_line.remarks
                }
                lines.append(line)

        # for product in plan.planned_product_ids.product_id:
        #     if product_ids and product.id not in product_ids:
        #         continue
        #
        #     line_data = {
        #         'product': product.name,
        #         'target': sum(plan.planning_line_ids.filtered(
        #             lambda l: l.product_id == product
        #         ).mapped('target_quantity')),
        #         'completed': sum(mos.filtered(
        #             lambda m: m.product_id == product
        #         ).mapped('product_qty'))
        #     }
        #     line_data['remaining'] = line_data['target'] - line_data['completed']
        #     lines.append(line_data)
        #
        return lines