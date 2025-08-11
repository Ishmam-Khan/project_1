from odoo import fields, models, api, _


class ProjectProjectInherited(models.Model):
    _inherit =  'project.project'

    def action_view_store_requisitions(self):
        self.ensure_one()
        return {
            'name': _('Store Requisitions'),
            'type': 'ir.actions.act_window',
            'res_model': 'requisition.master',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id), ('requisition_type', '=', 'use')],
            'context': {'default_project_id': self.id},
        }
    def action_view_purchase_requisitions(self):
        self.ensure_one()
        return {
            'name': _('Purchase Requisitions'),
            'type': 'ir.actions.act_window',
            'res_model': 'requisition.master',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id), ('requisition_type', '=', 'purchase')],
            'context': {'default_project_id': self.id},
        }
    def action_view_inventory_requisitions(self):
        self.ensure_one()
        return {
            'name': _('Inventory Requisitions'),
            'type': 'ir.actions.act_window',
            'res_model': 'requisition.master',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id), ('requisition_type', '=', 'inventory')],
            'context': {'default_project_id': self.id},
        }

