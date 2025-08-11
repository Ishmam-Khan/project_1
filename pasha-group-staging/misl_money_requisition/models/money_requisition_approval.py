from odoo import models, fields


class InheritedApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add = [('money', 'Money Requisition')],
        ondelete={'money': 'set default'}
    )


class InheritApprovalConfigLine(models.Model):
    _inherit = "approval.line"

    approval_type = fields.Selection(related="config_id.approval_type")