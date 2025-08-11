from odoo import fields, models, api


class CrmStageInherit(models.Model):
    _inherit = 'crm.stage'

    user_ids = fields.Many2many('res.users', string='Users')
