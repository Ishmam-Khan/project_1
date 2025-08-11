from odoo import fields, models


class ApprovalConfig(models.Model):
    _inherit = "approval.config"

    # approval_subtype = fields.Selection(
    #     [
    #         ('quick_purchase', 'Quick Purchase'),
    #         ('regular_purchase', 'Regular Purchase')
    #     ], string='Approval Subtype'
    # )
    approval_line_ids = fields.One2many('approval.line', 'config_id', string="Approval Lines")
