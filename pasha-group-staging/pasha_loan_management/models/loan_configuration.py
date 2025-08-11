from odoo import models, fields, api, _


class LoanConfiguration(models.Model):
    _name = 'loan.configuration'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Loan Configuration'

    name = fields.Char(string='Name', required=True)
    loan_type = fields.Selection([('short_term_loan', 'Short Term Loan'), ('long_term_loan', 'Long Term Loan')],
                                 string='Loan Type', tracking=True)
    interest_rate = fields.Float(string='Interest Rate(%)', tracking=True)
    overdue_rate = fields.Float(string='Overdue Interest Rate(%)', tracking=True)
    bank_id = fields.Many2one('res.bank', string='Bank Name', tracking=True)
    payment_type = fields.Selection([('adhoc', 'Ad-Hoc'), ('installment', 'Installment')], string='Payment Type',
                                    tracking=True)
    limit = fields.Float(string='Limit', tracking=True)
    liability_account_id = fields.Many2one('account.account', string='Liability Account', tracking=True)
    bank_interest_account_id = fields.Many2one('account.account', string='Bank Interest Account', tracking=True)
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.name} - {rec.payment_type} - {rec.bank_id.name}"
