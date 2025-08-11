from odoo import models, fields, api


class ProjectProject(models.Model):
    _inherit = 'project.project'

    @api.model_create_multi
    def create(self, vals_list):
        # Create projects first without analytic accounts
        projects = super().create(vals_list)

        # Create analytic accounts for each project
        analytic_accounts = self.env['account.analytic.account'].create([{
            'name': project.name,
            'plan_id': self.env['account.analytic.plan'].sudo().search([], limit=1).id,
            'company_id': project.company_id.id,
        } for project in projects])

        # Assign analytic accounts to projects
        for project, analytic_account in zip(projects, analytic_accounts):
            project.account_id = analytic_account

        return projects