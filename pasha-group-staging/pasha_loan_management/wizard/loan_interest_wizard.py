from odoo import models, fields, api, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta


class LoanInterestWizard(models.TransientModel):
    _name = 'loan.interest.wizard'
    _description = 'Manual Interest Generation Wizard'

    loan_id = fields.Many2one('loan.management', string="Loan")
    interest_date = fields.Date(string="Interest Calculation Date", required=True)

    @api.model
    def default_get(self, fields_list):
        res = super(LoanInterestWizard, self).default_get(fields_list)
        loan = self.env['loan.management'].sudo().browse(self._context.get('active_id'))
        res['loan_id'] = loan.id
        return res

    def action_generate_interest(self):
        self.ensure_one()
        loan = self.loan_id

        if not loan.loan_received_date or not loan.principle_amount:
            raise UserError("Loan must have a received date and principal amount.")

        if self.interest_date <= loan.loan_received_date:
            raise UserError("Interest date must be after the loan received date.")

        start_date = loan.last_interest_date or loan.loan_received_date
        end_date = self.interest_date

        if end_date <= start_date:
            raise UserError("Interest date must be after last interest date or loan received date.")

        days_diff = (end_date - start_date).days

        due_date = loan.loan_received_date + relativedelta(
            days=loan.no_of_days
        )

        is_overdue = end_date > due_date
        rate = loan.overdue_rate if is_overdue else loan.interest_rate
        interest_per_day = loan.principle_amount * (rate / 100.0) / 365
        total_interest = round(interest_per_day * days_diff, 2)
        total = round((loan.loan_line_ids[-1].rounding_total if loan.loan_line_ids else loan.principle_amount) + total_interest, 2)

        move = self.env['account.move'].sudo().create({
            'journal_id': loan.receiving_bank_journal_id.id,
            'date': end_date,
            'loan_interest_id': loan.id,
            'line_ids': [
                (0, 0, {
                    'account_id': loan.bank_interest_account_id.id,
                    'name': f'Interest (Overdue) for - {loan.name}' if is_overdue else f'Interest  for - {loan.name}',
                    'debit': total_interest,
                    'credit': 0,
                }),
                (0, 0, {
                    'account_id': loan.liability_account_id.id,
                    'name': f'Interest (Overdue) for - {loan.name}' if is_overdue else f'Interest  for - {loan.name}',
                    'debit': 0,
                    'credit': total_interest,
                }),
            ],
        })
        move.action_post()

        self.env['loan.management.line'].sudo().create({
            'loan_id': loan.id,
            'date': end_date,
            'amount': loan.principle_amount,
            'interest': total_interest,
            'rounding_total': total,
        })

        loan.last_interest_date = end_date
        loan.final_amount = total
