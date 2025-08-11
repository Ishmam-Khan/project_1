from odoo import models, fields


class InheritedApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('budget', 'Costing & Budget')],
        ondelete={'budget': 'set default'}
    )
