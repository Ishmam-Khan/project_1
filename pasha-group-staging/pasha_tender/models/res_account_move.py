from odoo import models, fields
from odoo.exceptions import ValidationError


class AccountMoveExt(models.Model):
    _inherit = "account.move"

    bank_guarantee_id = fields.Many2one('bank.guarantee', string='Bank Guarantee')
    performance_guarantee_id = fields.Many2one('performance.guarantee', string='Performance Guarantee')
    adv_performance_guarantee_id = fields.Many2one('advance.performance.guarantee', string='Advance Performance Guarantee')