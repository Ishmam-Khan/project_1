from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('journal_entry', 'Journal Entry')],
                                     ondelete={'journal_entry': 'set default'})


class AccountMoveApprovalHistory(models.Model):
    _name = 'account.move.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'journal_entry')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'journal_entry')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    move_id = fields.Many2one('account.move', string="Journal")
    notes = fields.Text(string="Notes", readonly=True)


class AccountMove(models.Model):
    _inherit = 'account.move'

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'journal_entry'), ('company_id', '=', company_id)]", readonly=True,
                                        help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].sudo().search(
                                            [('config_id.approval_type', '=', 'journal_entry'), ('company_id', '=', self.env.company.id)],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(default=False, string="Is Approved", readonly=True)
    approval_history_line_ids = fields.One2many('account.move.approval.history', 'move_id',
                                                string="Approval History")
    voucher_type = fields.Selection([('cash_payment_voucher', 'Cash Payment Voucher'), ('cash_receipt_voucher', 'Cash Receipt Voucher'),
                                     ('bank_payment_voucher', 'Bank Payment Voucher'), ('bank_receipt_voucher', 'Bank Receipt Voucher'),
                                     ('journal_voucher', 'Journal Voucher'), ('contra_voucher', 'Contra Voucher')], string="Voucher Type")

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['account.move.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'move_id': self.id,
            'notes': notes
        })

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'journal_entry'),
            ('company_id', '=', self.env.company.id),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self.write({
                'is_approved': True,
            })
            self.action_post()

    def action_sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id

        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'journal_entry'),
            ('company_id', '=', self.env.company.id),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        if previous_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def button_sent_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.sent.back.wizard.account.move',
            'view_id': self.env.ref('pasha_accounting.sent_back_wizard_form').id,
            'target': 'new',
        }

    def action_post(self):
        for move in self:
            if move.move_type == 'entry':
                approval_config = self.env['approval.config'].sudo().search([
                    ('approval_type', '=', 'journal_entry'),
                    ('company_id', '=', move.company_id.id)
                ], limit=1)

                if approval_config:
                    last_stage = self.env['approval.line'].sudo().search([
                        ('config_id', '=', approval_config.id),
                        ('company_id', '=', move.company_id.id)
                    ], order='sequence desc', limit=1)

                    if last_stage:
                        move.approval_stage_id = last_stage.id

        return super(AccountMove, self).action_post()
