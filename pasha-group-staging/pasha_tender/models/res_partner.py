from odoo import models, fields, api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_joint_venture = fields.Boolean(string="Is Joint Venture", default=False)
