from datetime import datetime
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class POApprovalHistory(models.Model):
    _name = 'po.approval.history'
    _description = 'PO Approval History'

    po_id = fields.Many2one(
        comodel_name='purchase.order', string="PO Reference",
        required=True, index=True, copy=False
    )
    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', 'Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('create', 'Create'), ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back'), ('review', 'Review')
        ], required=True
    )
    note = fields.Text('Note', translate=True)
