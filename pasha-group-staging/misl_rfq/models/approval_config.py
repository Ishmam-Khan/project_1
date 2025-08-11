from odoo import models, fields, api, _


class CSApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('cs', 'Comparative Statement'), ('po', 'Purchase Order'), ('rfq', 'RFQ')],
        ondelete={'cs': 'set default', 'po': 'set default', 'rfq': 'set default'}
    )

