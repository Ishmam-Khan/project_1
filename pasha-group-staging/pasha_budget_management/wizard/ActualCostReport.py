from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime
from datetime import date


class ActualCostPrintReportWizard(models.TransientModel):
    _name = 'actual.cost.print.report.wizard'
    _description = 'Actual Cost Print Report Wizard'


    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customers',
    )
    project_id = fields.Many2one("project.project", string="Project")

    date_from = fields.Date(string='From Date', default=lambda self: date.today().replace(day=1))
    date_to = fields.Date(string='To Date', default=lambda self: date.today())

    def action_print_report(self):
        self.ensure_one()

        report_data = self._get_budget_actual_data() or []

        data = {
            'company_id': self.company_id.id,
            'company': self.company_id.sudo(),
            'partner_id': self.partner_id.id,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'project_id': self.project_id.id,
            'doc_ids': self.ids,
            'doc_model': self._name,
            'docs': self,
            'report_data': report_data,
        }
        return self.env.ref('pasha_budget_management.report_action_actual_cost_print_report').report_action(self,
                                                                                                            data=data)

    def _get_budget_actual_data(self):
        # self.ensure_one()  # REMOVE THIS LINE

        domain = [('company_id', '=', self.company_id.id)]
        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))

        # if self.date_from:
        #     domain.append(('date_planned_start', '>=', self.date_from))
        # if self.date_to:
        #     domain.append(('date_planned_start', '<=', self.date_to))

        manufacturing_orders = self.env['mrp.production'].search(domain)

        report_data = []
        for mo in manufacturing_orders:
            mo_entry = {
                'mo_name': mo.name,
                'date': mo.date_start,
                'lines': []
            }

            for move in mo.move_raw_ids.filtered(lambda m: m.state == 'done'):
                unit_cost = move.product_id.standard_price
                quantity = move.quantity
                subtotal = unit_cost * quantity

                mo_entry['lines'].append({
                    'product': move.product_id.display_name,
                    'quantity': quantity,
                    'uom': move.product_uom.name,
                    'unit_cost': unit_cost,
                    'subtotal': subtotal
                })

            if mo_entry['lines']:
                report_data.append(mo_entry)

        return report_data



