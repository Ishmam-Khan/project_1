from odoo import models, fields


class ApprovalHistory(models.Model):
    _name = 'approval.history'
    _description = 'Approval History'

    date = fields.Datetime('Date')
    from_stage = fields.Many2one('approval.line', string="From Stage")
    to_stage = fields.Many2one('approval.line', string='To Stage')
    user_id = fields.Many2one('res.users', 'User')
    action_type = fields.Selection(
        [
            ('create', 'Create'),
            ('approval', 'Approved'),
            ('sent_back', 'Sent Back'),
            ('cancel', 'Cancel'),
            ('reset', 'Reset')
        ]
    )
    is_send_back = fields.Boolean(string='Is Send Back', default=True)
    send_back_note = fields.Char(string='Send Back Note')
    requisition_id = fields.Many2one('requisition.master', string='Store Requisition', ondelete='cascade')
