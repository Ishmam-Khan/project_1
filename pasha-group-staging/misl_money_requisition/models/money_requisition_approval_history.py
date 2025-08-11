from odoo import models, fields
from odoo.api import ondelete


class MoneyApprovalHistory(models.Model):
    _name = 'money.requisition.approval.history'
    _description = 'Money Requisition Approval History'

    money_requisition_id = fields.Many2one('money.requisition', string='Money Requisition Approval',
                                           ondelete='cascade')
    date = fields.Datetime('Date')
    from_stage = fields.Many2one('approval.line', string="From Stage")
    to_stage = fields.Many2one('approval.line', string='To Stage')
    user_id = fields.Many2one('res.users', 'User')
    action_type = fields.Selection(
        [
            ('create', 'Create'),
            ('approval', 'Approved'),
            ('sent_approval_back', 'Sent Back'),
            ('cancel', 'Cancel'),
            ('reset', 'Reset')
        ]
    )
    is_send_back = fields.Boolean(string='Is Send Back', default=True)
    send_back_note = fields.Char(string='Send Back Note')
    requisition_id = fields.Many2one('requisition.master', string='Store Requisition', ondelete='cascade')

