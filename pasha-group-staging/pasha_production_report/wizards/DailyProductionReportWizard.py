from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DailyProductionReportWizard(models.TransientModel):
    _name = 'daily.production.report.wizard'
    _description = 'Daily Production Report Wizard'

    date_from = fields.Date(string='From Date', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)
    plan_ids = fields.Many2many('so.production.planning', string='Plans')
    product_ids = fields.Many2many('product.product', string='Products')

    def action_print_report(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.report',
            'report_name': 'pasha_production_report.report_daily_production',
            'report_type': 'qweb-pdf',
            'data': {
                'wizard_data': self.read()[0],
                'plan_ids': self.plan_ids.ids,
                'product_ids': self.product_ids.ids,
                'date_from': self.date_from,
                'date_to': self.date_to
            },
            'context': self.env.context
        }

    def _get_domain(self):
        domain = []
        if self.date_from and self.date_to:
            domain += [
                ('from_date', '<=', self.date_to),
                ('to_date', '>=', self.date_from),
            ]
        if self.product_ids:
            domain.append(('product_id', 'in', self.product_ids.ids))
        if self.plan_ids:
            domain.append(('planning_id', 'in', self.plan_ids.ids))
        return domain
