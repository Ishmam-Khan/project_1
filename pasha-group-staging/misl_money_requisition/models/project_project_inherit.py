from odoo import fields, models, api


class ProjectProjectInherit(models.Model):
    _inherit =  'project.project'

    def action_open_money_requisitions(self):
        self.ensure_one()
        return {
            'name': 'Money Requisitions',
            'type': 'ir.actions.act_window',
            'res_model': 'money.requisition',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id)],
            'context': {'default_project_id': self.id},
        }
