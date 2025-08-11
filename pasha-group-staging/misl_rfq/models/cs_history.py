from odoo import api, fields, models, _


class CSApprovalHistory(models.Model):
    _name = 'cs.approval.history'
    _description = 'RFQ Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', string='Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('create', 'Create'),
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back'),
            ('review', 'Review')
        ],
        required=True
    )
    cs_id = fields.Many2one(
        comodel_name='comparative.statement',
        string="CS Reference",
        required=True,
        # Ensure that related records are handled
        index=True,
        copy=False
    )
    note = fields.Text('Note', translate=True)
