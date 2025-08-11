from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _name = 'approval.config'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Approval Config'

    name = fields.Char(string='Approval Name', required=True, tracking=True, help="Name of the Approval")
    approval_type = fields.Selection([('none', 'None')], string="Approval Type", required=True, tracking=True,
                                     help="Type of the Approval", default='none')
    approval_line_ids = fields.One2many('approval.line', 'config_id', string="Approval Lines")
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
    )


class ApprovalLine(models.Model):
    _name = 'approval.line'
    _description = 'Approval Line'
    _order = 'sequence, id'

    sequence = fields.Integer("Sequence", default=1)
    name = fields.Char(string="Approval Stage Name", required=True, help="Name of the Approval Stage")
    user_ids = fields.Many2many('res.users', string="Users", help="Users to be assigned for the Approval Stage")
    config_id = fields.Many2one('approval.config', string="Approval Config")

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        related="config_id.company_id",
        required=True,
    )

    def is_initial(self):
        """Check if this line is the initial approval stage."""
        # Find the line with the lowest sequence in the same approval config
        initial_line = self.search([('config_id', '=', self.config_id.id)], order='sequence', limit=1)
        return self == initial_line

    def is_final(self):
        """Check if this line is the final approval stage."""
        # Find the line with the highest sequence in the same approval config
        final_line = self.search([('config_id', '=', self.config_id.id)], order='sequence desc', limit=1)
        return self == final_line
