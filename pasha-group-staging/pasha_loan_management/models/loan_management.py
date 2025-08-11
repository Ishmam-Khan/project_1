from odoo import models, fields, api, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta
from calendar import monthrange
from odoo.tools.float_utils import float_is_zero


class AccountMove(models.Model):
    _inherit = 'account.move'

    loan_interest_id = fields.Many2one('loan.management', string='Loan Interest Move')
    loan_installment_id = fields.Many2one('loan.management', string='Loan Installment Move')


class LoanManagement(models.Model):
    _name = 'loan.management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Loan Management'

    name = fields.Char(string='Name', readonly=True, copy=False, default='New')
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)
    config_id = fields.Many2one('loan.configuration', string="Loan Configuration")
    loan_type = fields.Selection(related='config_id.loan_type', store=True, string='Loan Type')
    interest_rate = fields.Float(related='config_id.interest_rate', store=True, string='Interest Rate(%)')
    overdue_rate = fields.Float(related='config_id.overdue_rate', store=True, string='Overdue Interest Rate(%)')
    bank_id = fields.Many2one(related='config_id.bank_id', store=True, string='Bank Name')
    payment_type = fields.Selection(related='config_id.payment_type', store=True, string='Payment Type')
    limit = fields.Float(related='config_id.limit', store=True, string='Limit')
    liability_account_id = fields.Many2one(related='config_id.liability_account_id', store=True,
                                           string='Liability Account')
    bank_interest_account_id = fields.Many2one(related='config_id.bank_interest_account_id', store=True,
                                               string='Bank Interest Account')
    principle_amount = fields.Float(string='Principle Amount')
    final_amount = fields.Float(string='Final Amount to Pay')
    receiving_bank_journal_id = fields.Many2one('account.journal', string='Receiving Bank Journal',
                                                domain="[('type', 'in', ('bank', 'cash'))]")
    date = fields.Date(string='Loan Date')
    period_type = fields.Selection([('days', 'Days'), ('months', 'Months')], string='Period Type')
    no_of_days = fields.Integer(string='Number of Days')
    no_of_months = fields.Integer(string='Number of Months')
    loan_line_ids = fields.One2many('loan.management.line', 'loan_id', string='Loan Lines')
    loan_receiving_move_id = fields.Many2one('account.move', string='Loan Receiving Move')
    payment_move_id = fields.Many2one('account.move', string='Payment Move')
    state = fields.Selection([('draft', 'Draft'), ('approved', 'Approved'), ('received', 'Received'), ('paid', 'Paid'),
                              ('cancel', 'Cancel')], default='draft', string='Status')
    loan_received_date = fields.Date(string='Loan Received Date')
    interest_move_ids = fields.One2many('account.move', 'loan_interest_id', string='Interest Journal Entries')
    interest_journal_entry_count = fields.Integer(compute='compute_interest_journal_entry_count', store=True,
                                                  string='Interest Journal Entries Count')
    total_interest = fields.Float(string="Total Interest", compute="_compute_total_interest", store=True)
    last_interest_date = fields.Date(string='Last Interest Date')


    #---- The following fields will be used in installment payment types ----#
    installment_line_ids = fields.One2many('installment.line', 'loan_id', string='Installment Lines')
    installment_amount = fields.Float(string='Installment Amount')
    installment_move_ids = fields.One2many('account.move', 'loan_installment_id', string='Installment Journal Entries')
    installment_move_count = fields.Integer(compute='_compute_installment_move_count', store=True,
                                            string='Installment Journal Entries Count')

    @api.constrains('installment_amount')
    def _check_installment_amount(self):
        for loan in self:
            if loan.installment_amount > loan.principle_amount:
                raise UserError(_('Installment Amount must be less than or equal to Principal Amount'))

    def action_view_installment_moves(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Installment Journal Entries',
            'view_mode': 'list,form',
            'res_model': 'account.move',
            'domain': [('loan_installment_id', '=', self.id)],
            'context': {'create': False, 'delete': False, 'edit': False}
        }

    @api.depends('installment_move_ids')
    def _compute_installment_move_count(self):
        for loan in self:
            loan.installment_move_count = len(loan.installment_move_ids) if loan.installment_move_ids else 0

    @api.constrains('principle_amount')
    def _check_principle_amount(self):
        for loan in self:
            if loan.principle_amount <= 0:
                raise UserError(_('Principle Amount must be greater than 0'))

    def button_make_payment(self):
        self.ensure_one()
        if self.final_amount == 0:
            raise UserError(_('Final Amount to Pay must be greater than 0'))

        move = self.env['account.move'].sudo().create({
            'journal_id': self.receiving_bank_journal_id.id,
            'date': fields.Date.context_today(self),
            'line_ids': [
                (0, 0, {
                    'account_id': self.receiving_bank_journal_id.default_account_id.id,
                    'debit': 0,
                    'name': 'Loan Paid',
                    'credit': self.final_amount,
                }),
                (0, 0, {
                    'account_id': self.liability_account_id.id,
                    'credit': 0,
                    'name': 'Loan Paid',
                    'debit': self.final_amount,
                }),
            ],
        })

        move.action_post()
        self.payment_move_id = move.id
        self.state = 'paid'
        self.message_post(body=_(f"Loan has been paid successfully by {self.env.user.name}."))

    def action_view_payment_account_move(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Loan Payment Move',
            'view_mode': 'list,form',
            'res_model': 'account.move',
            'res_id': self.payment_move_id.id,
            'domain': [('id', '=', self.payment_move_id.id)],
            'context': {'create': False, 'delete': False, 'edit': False}
        }

    @api.depends('loan_line_ids.interest', 'installment_line_ids.interest', 'payment_type')
    def _compute_total_interest(self):
        for loan in self:
            if loan.payment_type == 'adhoc':
                loan.total_interest = sum(loan.loan_line_ids.mapped('interest')) if loan.loan_line_ids else 0
            elif loan.payment_type == 'installment':
                loan.total_interest = sum(loan.installment_line_ids.mapped('interest')) if loan.installment_line_ids else 0
            else:
                loan.total_interest = 0

    @api.depends('interest_move_ids')
    def compute_interest_journal_entry_count(self):
        for rec in self:
            rec.interest_journal_entry_count = len(rec.interest_move_ids) if rec.interest_move_ids else 0

    def action_view_interest_moves(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Interest Journal Entries',
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.interest_move_ids.ids)],
            'context': {'create': False, 'delete': False},
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('loan.management') or _('New')
        return super(LoanManagement, self).create(vals_list)

    def button_generate_interest(self):
        for rec in self:
            rec.loan_line_ids.unlink()

            if not rec.date or not rec.loan_period or not rec.loan_amount:
                raise UserError("Loan date, period, and amount are required.")

            monthly_rate = rec.interest_rate / 100.0
            outstanding = rec.loan_amount
            lines = []

            start_date = rec.date
            current_date = start_date

            for i in range(1, rec.loan_period + 1):
                year = current_date.year
                month = current_date.month
                days_in_month = monthrange(year, month)[1]
                end_of_month = current_date.replace(day=days_in_month)

                if i == 1:
                    remaining_days = (end_of_month - current_date).days + 1
                    interest = round(outstanding * monthly_rate * (remaining_days / days_in_month), 2)
                else:
                    interest = round(outstanding * monthly_rate, 2)

                outstanding += interest
                total_outstanding = round(outstanding, 2)

                lines.append((0, 0, {
                    'date': end_of_month,
                    'amount': rec.loan_amount,
                    'interest': interest,
                    'rounding_total': total_outstanding,
                }))

                current_date = end_of_month + relativedelta(days=1)

            rec.loan_line_ids = lines

    def button_receive_loan(self):
        self.ensure_one()
        if not self.receiving_bank_journal_id or not self.period_type:
            raise UserError("Please set the Receiving Bank Journal and Period Type.")

        if self.period_type == 'months' and self.no_of_months <= 0:
            raise UserError("Number of months must be greater than 0.")

        if self.period_type == 'days' and self.no_of_days <= 0:
            raise UserError("Number of days must be greater than 0.")

        move = self.env['account.move'].sudo().create({
            'journal_id': self.receiving_bank_journal_id.id,
            'date': fields.Date.context_today(self),
            'line_ids': [
                (0, 0, {
                    'account_id': self.liability_account_id.id,
                    'debit': 0,
                    'name': 'Loan Received',
                    'credit': self.principle_amount,
                }),
                (0, 0, {
                    'account_id': self.receiving_bank_journal_id.default_account_id.id,
                    'credit': 0,
                    'name': 'Loan Received',
                    'debit': self.principle_amount,
                }),
            ],
        })

        move.action_post()
        self.loan_receiving_move_id = move.id
        self.loan_received_date = fields.Date.context_today(self)
        self.state = 'received'
        self.message_post(body=_(f"Loan has been received successfully by {self.env.user.name}."))

    def button_cancel_loan(self):
        for rec in self:
            rec.state = 'cancel'
            rec.message_post(body=_(f"Loan has been cancelled by {self.env.user.name}."))

    def button_approve_loan(self):
        for rec in self:
            rec.state = 'approved'
            rec.message_post(body=_(f"Loan has been approved by {self.env.user.name}."))

    def action_view_received_account_move(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Loan Receiving Move',
            'view_mode': 'list,form',
            'res_model': 'account.move',
            'res_id': self.loan_receiving_move_id.id,
            'domain': [('id', '=', self.loan_receiving_move_id.id)],
            'context': {'create': False, 'delete': False, 'edit': False}
        }

    @api.model
    def cron_generate_interest_entries(self):
        today = fields.Date.context_today(self)
        loans = self.search([('state', '=', 'received'), ('loan_received_date', '!=', False)])

        for loan in loans:
            # if these infos are missing then skip --> Farhan
            if not loan.loan_received_date or not loan.principle_amount:
                continue

            prev_total = loan.loan_line_ids[-1].rounding_total if loan.loan_line_ids else loan.principle_amount

            # this is for daily int calculation --> Farhan
            if loan.period_type == 'days':
                due_date = loan.loan_received_date + relativedelta(days=loan.no_of_days)

                if (today - loan.loan_received_date).days < loan.no_of_days:
                    # if all interest is already posted --> Farhan
                    if len(loan.loan_line_ids) >= loan.no_of_days:
                        continue

                    interest = round(loan.principle_amount * (loan.interest_rate / 100.0) / 365, 2)

                # this is for monthly overdue calculation --> Farhan
                elif today > due_date:
                    interest = round(loan.principle_amount * (loan.overdue_rate / 100.0) / 365, 2)

                else:
                    continue

                total = round(prev_total + interest, 2)

                move = self.env['account.move'].sudo().sudo().create({
                    'journal_id': loan.receiving_bank_journal_id.id,
                    'date': today,
                    'loan_interest_id': loan.id,
                    'line_ids': [
                        (0, 0, {
                            'account_id': loan.bank_interest_account_id.id,
                            'name': 'Daily Interest Accrued (Overdue)' if today > due_date else 'Daily Interest Accrued',
                            'debit': interest,
                            'credit': 0,
                        }),
                        (0, 0, {
                            'account_id': loan.liability_account_id.id,
                            'name': 'Daily Interest Accrued (Overdue)' if today > due_date else 'Daily Interest Accrued',
                            'debit': 0,
                            'credit': interest,
                        }),
                    ],
                })
                move.action_post()

                self.env['loan.management.line'].sudo().create({
                    'loan_id': loan.id,
                    'date': today,
                    'amount': loan.principle_amount,
                    'interest': interest,
                    'rounding_total': total,
                })

            # monthly interest calculation --> Farhan
            elif loan.period_type == 'months':
                due_date = loan.loan_received_date + relativedelta(months=loan.no_of_months)

                months_elapsed = len(loan.loan_line_ids) # means the number of posted entries --> Farhan
                expected_date = loan.loan_received_date + relativedelta(months=months_elapsed)

                # Only post interest on expected dates --> Farhan
                if today == expected_date:
                    if months_elapsed < loan.no_of_months:
                        interest = round(loan.principle_amount * (loan.interest_rate / 100.0) / 12, 2)

                    # Overdue interest calculation --> Farhan
                    elif today > due_date:
                        interest = round(loan.principle_amount * (loan.overdue_rate / 100.0) / 12, 2)

                    else:
                        continue

                    total = round(prev_total + interest, 2)

                    move = self.env['account.move'].sudo().create({
                        'journal_id': loan.receiving_bank_journal_id.id,
                        'date': today,
                        'loan_interest_id': loan.id,
                        'line_ids': [
                            (0, 0, {
                                'account_id': loan.bank_interest_account_id.id,
                                'name': 'Monthly Interest Accrued (Overdue)' if today > due_date else 'Monthly Interest Accrued',
                                'debit': interest,
                                'credit': 0,
                            }),
                            (0, 0, {
                                'account_id': loan.liability_account_id.id,
                                'name': 'Monthly Interest Accrued (Overdue)' if today > due_date else 'Monthly Interest Accrued',
                                'debit': 0,
                                'credit': interest,
                            }),
                        ],
                    })
                    move.action_post()

                    self.env['loan.management.line'].sudo().create({
                        'loan_id': loan.id,
                        'date': today,
                        'amount': loan.principle_amount,
                        'interest': interest,
                        'rounding_total': total,
                    })

                else:
                    continue

            if loan.loan_line_ids:
                loan.final_amount = loan.loan_line_ids[-1].rounding_total # means the last cumulative total --> Farhan

    def button_create_interest(self):
        self.ensure_one()
        return {
            'name': _('Interest'),
            'type': 'ir.actions.act_window',
            'res_model': 'loan.interest.wizard',
            'view_mode': 'form',
            'view_type': 'form',
            'view_id': self.env.ref('pasha_loan_management.view_interest_wizard_form').id,
            'target': 'new',
            'context': {
                'default_loan_id': self.id
            }
        }

    def unlink(self):
        for rec in self:
            if rec.state not in ('draft', 'approved'):
                raise UserError(_("You can only delete a loan in Draft or Approved state."))

        return super(LoanManagement, self).unlink()

    def button_generate_installment_schedule(self):
        self.ensure_one()

        if self.installment_amount <= 0:
            raise UserError(_("Installment Amount must be greater than 0."))

        if not self.loan_received_date:
            raise UserError(_("Loan Received Date is required."))

        if not self.principle_amount:
            raise UserError(_("Principal Amount must be provided."))

        if not self.no_of_months or self.no_of_months <= 0:
            raise UserError(_("Number of Months must be provided and > 0."))

        if not self.interest_rate:
            raise UserError(_("Interest Rate must be provided."))

        self.installment_line_ids.unlink()

        opening_principal = self.principle_amount
        current_date = self.loan_received_date
        lines = []

        while not float_is_zero(opening_principal, precision_digits=2):
            year = current_date.year
            month = current_date.month
            days_in_month = monthrange(year, month)[1]
            due_date = current_date + relativedelta(days=days_in_month)

            interest = round(opening_principal * (self.interest_rate / 100.0) / self.no_of_months, 2)
            principal_part = round(self.installment_amount - interest, 2)

            if principal_part > opening_principal:
                principal_part = opening_principal
                installment = round(principal_part + interest, 2)
            else:
                installment = self.installment_amount

            closing_principal = round(opening_principal - principal_part, 2)

            lines.append((0, 0, {
                'loan_id': self.id,
                'opening_principal': opening_principal,
                'installment': installment,
                'interest': interest,
                'due_date': due_date,
                'closing_principal': closing_principal,
            }))

            opening_principal = closing_principal
            current_date = due_date

        self.installment_line_ids = lines


class LoanManagementLine(models.Model):
    _name = 'loan.management.line'
    _description = 'Loan Management Line'

    loan_id = fields.Many2one('loan.management', string="Loan Management", ondelete='cascade', index=True)
    date = fields.Date(string='Date')
    amount = fields.Float(string="Principal Amount")
    interest = fields.Float(string="Interest")
    rounding_total = fields.Float(string="Total Outstanding")


class InstallmentLine(models.Model):
    _name = 'installment.line'
    _description = 'Installment Line'

    loan_id = fields.Many2one('loan.management', string="Loan", ondelete='cascade', index=True)
    opening_principal = fields.Float(string="Opening Principal")
    installment = fields.Float(string="Installment")
    interest = fields.Float(string="Interest")
    due_date = fields.Date(string="Due Date")
    closing_principal = fields.Float(string="Closing Principal")
    payment_status = fields.Selection([('paid', 'Paid'), ('unpaid', 'Unpaid')], default='unpaid', string="Payment Status")

    def button_make_payment(self):
        self.ensure_one()
        move = self.env['account.move'].sudo().create({
            'journal_id': self.loan_id.receiving_bank_journal_id.id,
            'date': fields.Date.context_today(self),
            'loan_installment_id': self.loan_id.id,
            'line_ids': [
                (0, 0, {
                    'account_id': self.loan_id.receiving_bank_journal_id.default_account_id.id,
                    'debit': 0,
                    'name': f'Installment Paid for loan {self.loan_id.name} at {self.due_date}' ,
                    'credit': self.installment,
                }),
                (0, 0, {
                    'account_id': self.loan_id.liability_account_id.id,
                    'credit': 0,
                    'name': f'Installment Paid for loan {self.loan_id.name} at {self.due_date}',
                    'debit': self.installment,
                }),
            ],
        })

        move.action_post()
        self.payment_status = 'paid'
