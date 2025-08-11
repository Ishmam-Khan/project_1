from odoo import fields, models, api, _


class ResCompany(models.Model):
    _inherit = "res.company"

    advance_account_id = fields.Many2one('account.account', string="Advance Account")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    advance_account_id = fields.Many2one(
        comodel_name='account.account',
        related="company_id.advance_account_id",
        string="Advance Account", readonly=False,
        domain="[('account_type', '=', 'liability_payable')]",
        help="Payable account for Advance"
    )