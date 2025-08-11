from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ReceiveFund(models.Model):
    _name = 'receive.fund'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'receive Fund'

    from_company_id = fields.Many2one('res.company', string='From Company', default=lambda self: self.env.company,
                                      required=True)
    to_company_id = fields.Many2one('res.company', string='To Company', required=True)

    date = fields.Date(string='Date', default=fields.Date.today)
    amount = fields.Float(string='Amount', required=True)
    to_journal_id = fields.Many2one('account.journal', string='To Journal', domain="[('type', 'in', ['cash', 'bank'])]")
    name = fields.Char(string='Name', readonly=True, copy=False, default='New')
    requesting_person_id = fields.Many2one('res.partner', default=lambda self: self.env.user.partner_id,
                                           string='Requesting Person')
    state = fields.Selection(
        [('draft', 'Draft'), ('confirm', 'Confirm'), ('sent', 'Sent'), ('received', 'Received'), ('cancel', 'Cancel')],
        default='draft', string='Status')
    is_sent = fields.Boolean(string='Is Sent', default=False)
    is_settled = fields.Boolean(string='Is Settled', default=False)
    send_fund_id = fields.Many2one('send.fund', string='Send Fund', ondelete='cascade')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('receive.fund') or _('New')
        return super(ReceiveFund, self).create(vals_list)


    def action_received(self):
        for rec in self:
            if rec.state == 'received':
                raise UserError('Already Received')
            if rec.state != 'sent':
                raise UserError('Please Send Request First')
            else:
                debit_account_id = rec.to_company_id.liability_account_id.id
                credit_account_id = rec.to_journal_id.default_account_id.id
                journal_entry = self.env['account.move'].create({
                    'journal_id': rec.to_journal_id.id,
                    'ref': rec.name,
                    'line_ids': [
                        (0, 0, {
                            'account_id': debit_account_id,
                            'debit': rec.amount
                        }),
                        (0, 0, {
                            'account_id': credit_account_id,
                            'credit': rec.amount
                        }),
                    ]
                })
                journal_entry.action_post()
                rec.is_settled = True
                rec.state = 'received'

    def action_sent(self):
        for rec in self:
            if rec.state == 'sent':
                raise UserError('Already Sent')
            else:
                send_fund = self.env['send.fund'].create({
                    'from_company_id': rec.to_company_id.id,
                    'to_company_id': rec.from_company_id.id,
                    'date': rec.date,
                    'amount': rec.amount,
                    'name': rec.name,
                    'receive_fund_id': rec.id
                })
                rec.send_fund_id = send_fund.id
                rec.state = 'sent'

    def action_confirm(self):
        for rec in self:
            if rec.state == 'confirm':
                raise UserError('Already Confirmed')
            rec.state = 'confirm'

    def action_cancel(self):
        for rec in self:
            if rec.state not in ('draft', 'confirm') or rec.is_sent or rec.is_settled:
                raise UserError('cannot cancel sent or settled')
            if rec.state == 'cancel':
                raise UserError('Already Cancelled')
            rec.state = 'cancel'


class SendFund(models.Model):
    _name = 'send.fund'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Send Fund'

    from_company_id = fields.Many2one('res.company', string='From Company', default=lambda self: self.env.company,
                                      required=True)
    to_company_id = fields.Many2one('res.company', string='To Company', required=True)
    date = fields.Date(string='Date', default=fields.Date.today)
    amount = fields.Float(string='Amount', required=True)
    from_journal_id = fields.Many2one('account.journal', string='From Journal')
    name = fields.Char(string='Name', readonly=True, copy=False, default='New')
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm'), ('settled', 'Settled'), ('cancel', 'Cancel')],
                             default='draft', string='Status')
    sending_person_id = fields.Many2one('res.partner', string='Sending Person')
    receive_fund_id = fields.Many2one('receive.fund', string='Receive Fund', ondelete='cascade')
    is_received = fields.Boolean(string='Is Received', default=False)
    is_settled = fields.Boolean(string='Is Settled', default=False)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('send.fund') or _('New')
        return super(SendFund, self).create(vals_list)

    def action_settled(self):
        for rec in self:
            if rec.state == 'settled':
                raise UserError('Already Settled')
            if rec.state != 'confirm':
                raise UserError('Please Confirm First')
            debit_account_id = rec.to_company_id.loan_account_id.id
            credit_account_id = rec.from_journal_id.default_account_id.id
            journal_entry = self.env['account.move'].create({
                'journal_id': rec.from_journal_id.id,
                'ref': rec.name,
                'line_ids': [
                    (0, 0, {
                        'account_id': debit_account_id,
                        'debit': rec.amount
                    }),
                    (0, 0, {
                        'account_id': credit_account_id,
                        'credit': rec.amount
                    }),
                ]
            })
            journal_entry.action_post()
            rec.receive_fund_id.action_received()
            rec.sending_person_id = self.env.user.partner_id.id
            rec.is_settled = True
            rec.state = 'settled'

    def action_confirm(self):
        for rec in self:
            if rec.state == 'confirm':
                raise UserError('Already Confirmed')
            rec.state = 'confirm'

    def action_cancel(self):
        for rec in self:
            if rec.state not in ('draft', 'confirm') or rec.is_received or rec.is_settled:
                raise UserError('cannot cancel received or settled')
            if rec.state == 'cancel':
                raise UserError('Already Cancelled')
            rec.state = 'cancel'
