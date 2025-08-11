from datetime import datetime

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class MoneyRequisitionRemainingHistoryLine(models.Model):
    _name = 'money.requisition.remaining.history.line'
    _description = 'IOU Remaining History Line'

    money_requisition_id = fields.Many2one('money.requisition', string='Money Requisition', ondelete='cascade')
    returned_date = fields.Date(string='Returned Date')
    remaining_amount = fields.Monetary(string='Remaining Amount')
    currency_id = fields.Many2one('res.currency', string='Currency', related='money_requisition_id.currency_id',
                                  store=True)
    payment_return_journal = fields.Many2one('account.journal', string='Return Journal')
