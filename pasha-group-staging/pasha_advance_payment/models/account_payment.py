from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('vendor_payment', 'Vendor Payment')],
                                     ondelete={'vendor_payment': 'set default'})


class ApprovalHistory(models.Model):
    _name = 'vendor.payment.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'vendor_payment')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'vendor_payment')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    payment_id = fields.Many2one('account.payment', string="Payment")
    notes = fields.Text(string="Notes", readonly=True)


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'vendor_payment'), ('company_id', '=', company_id)]", readonly=True,
                                        help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].sudo().search(
                                            [('config_id.approval_type', '=', 'vendor_payment'), ('company_id', '=',self.env.company.id)],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(default=False, string="Is Approved", readonly=True)
    approval_history_line_ids = fields.One2many('vendor.payment.approval.history', 'payment_id',
                                                string="Approval History")
    bill_reconcile_move_line_ids = fields.Many2many('account.move.line', readonly=True, copy=False)

    def action_post(self):
        res = super().action_post()
        for rec in self:
            if rec.bill_reconcile_move_line_ids:
                domain = [
                    ('parent_state', '=', 'posted'),
                    ('account_type', 'in', ('asset_receivable', 'liability_payable')),
                    ('reconciled', '=', False),
                ]
                payment_lines = rec.move_id.line_ids.filtered_domain(domain)
                bill_lines = rec.bill_reconcile_move_line_ids
                for account in payment_lines.account_id:
                    (payment_lines + bill_lines) \
                        .filtered_domain([('account_id', '=', account.id), ('reconciled', '=', False)]) \
                        .reconcile()

        return res

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['vendor.payment.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'payment_id': self.id,
            'notes': notes
        })

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'vendor_payment'),
            ('sequence', '>', current_stage.sequence),
            ('company_id', '=', self.env.company.id)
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
            ('config_id.approval_type', '=', 'vendor_payment'),
            ('sequence', '<', current_stage.sequence),
            ('company_id', '=', self.env.company.id)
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
            'res_model': 'approval.sent.back.wizard.vendor.payment',
            'view_id': self.env.ref('pasha_advance_payment.sent_back_wizard_form').id,
            'target': 'new',
        }