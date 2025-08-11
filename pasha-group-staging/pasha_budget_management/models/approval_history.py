from odoo import models, fields


class BudgetApprovalHistory(models.Model):
    _name = 'budget.approval.history'
    _description = 'Budget Approval History'

    date = fields.Datetime('Date')
    from_stage = fields.Many2one('approval.line', string="From Stage")
    to_stage = fields.Many2one('approval.line', string='To Stage')
    user_id = fields.Many2one('res.users', 'User')
    action_type = fields.Selection(
        [
            ('create', 'Create'),
            ('approval', 'Approval'),
            ('sent_approval_back', 'Send Back'),
            ('cancel', 'Cancel'),
            ('reset', 'Reset')
        ]
    )
    is_send_back = fields.Boolean(string='Is Send Back', default=True)
    send_back_note = fields.Char(string='Send Back Note')
    budget_management_id = fields.Many2one('budget.management', string='Budget', ondelete='cascade')
