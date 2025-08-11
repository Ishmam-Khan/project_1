from odoo import models, fields, api

class ResCompany(models.Model):
    _inherit = 'res.company'

    loan_account_id = fields.Many2one('account.account', string='Loan Account')
    liability_account_id = fields.Many2one('account.account', string='Liability Account')
