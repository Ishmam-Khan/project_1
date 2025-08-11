from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ProductionPlanningReportWizard(models.TransientModel):
    _name = 'production.planning.report.wizard'
    _description = 'Production Planning Report Wizard'

    date_from = fields.Date(string='From Date', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)
    product_ids = fields.Many2many('product.product', string='Products')
    plan_ids = fields.Many2many('so.production.planning', string='Plans')

    def action_print_report(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.report',
            'report_name': 'pasha_production_report.report_production_planning',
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
        if self.date_from:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        if self.product_ids:
            domain.append(('product_id', 'in', self.product_ids.ids))
        if self.plan_ids:
            domain.append(('planning_id', 'in', self.plan_ids.ids))
        return domain
