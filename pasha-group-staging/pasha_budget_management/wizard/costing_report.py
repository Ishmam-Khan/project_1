from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime
from odoo.exceptions import UserError
from datetime import date


class CostingPrintReportWizard(models.TransientModel):
    _name = 'costing.print.report.wizard'
    _description = 'Costing Print Report Wizard'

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
    budget_id = fields.Many2one("budget.management", string="Budget")

    date_from = fields.Date(string='From Date', default=lambda self: date.today().replace(day=1))
    date_to = fields.Date(string='To Date', default=lambda self: date.today())


    def action_print_costing_report(self):
        self.ensure_one()

        # If user explicitly selected a budget, print it directly
        if self.budget_id:
            return self.budget_id.print_costing_excel_report()

        # Else build a domain filter
        domain = [('company_id', '=', self.company_id.id)]
        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))
        if self.partner_id:
            domain.append(('partner_id', '=', self.partner_id.id))
        if self.date_from:
            domain.append(('date_planned_start', '>=', self.date_from))
        if self.date_to:
            domain.append(('date_planned_start', '<=', self.date_to))

        budgets = self.env['budget.management'].search(domain)

        if not budgets:
            raise UserError("No budgets found for the given criteria.")

        if len(budgets) == 1:
            return budgets.print_costing_excel_report()

        # Optional: batch print logic
        # If you have a batch Excel export method on budget.management, call it:
        # return budgets.print_batch_costing_excel_report()

        raise UserError("Multiple budgets found. Please select a specific budget or refine your filters.")

    def action_print_costing_vs_actual_report(self):
        self.ensure_one()

        # If user explicitly selected a budget, print it directly
        if self.budget_id:
            return self.budget_id.print_cost_vs_actual_excel_report()

        # Else build a domain filter
        domain = [('company_id', '=', self.company_id.id)]
        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))
        if self.partner_id:
            domain.append(('partner_id', '=', self.partner_id.id))
        if self.date_from:
            domain.append(('date_planned_start', '>=', self.date_from))
        if self.date_to:
            domain.append(('date_planned_start', '<=', self.date_to))

        budgets = self.env['budget.management'].search(domain)

        if not budgets:
            raise UserError("No budgets found for the given criteria.")

        if len(budgets) == 1:
            return budgets.print_cost_vs_actual_excel_report()


        raise UserError("Multiple budgets found. Please select a specific budget or refine your filters.")

