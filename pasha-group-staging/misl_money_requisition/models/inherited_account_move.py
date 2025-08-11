from email.policy import default

from odoo import api, models, fields, _
from odoo.exceptions import UserError


class InheritedAccountMove(models.Model):
    _inherit = 'account.move'

    all_money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_money_req_to_bill',
        store=False
    )
    purchase_requisition_type = fields.Selection(
        [('cash_purchase', 'Cash Purchase'), ('credit_purchase', 'Credit Purchase'),
            ('local_purchase', 'Local Purchase')], string="Purchase Type", tracking=True)

    has_money_requisition = fields.Boolean(string='Has Money Requisition', default=False)
    def action_register_payment(self):
        result = super().action_register_payment()

        result['context']['default_has_money_requisition'] = True if self.all_money_requisitions_ids else False
        result['context']['default_journal_id'] = self.all_money_requisitions_ids.iou_journal_id.id if self.all_money_requisitions_ids.iou_journal_id else False
        return result

    def _compute_money_req_to_bill(self):
        for rec in self:
            rec.all_money_requisitions_ids = self.env['money.requisition'].browse([])

            if rec.invoice_origin:
                po_id = self.env['purchase.order'].search([('name', '=', rec.invoice_origin)], limit=1)
                if po_id and po_id.all_money_requisitions_ids:
                    rec.all_money_requisitions_ids = po_id.all_money_requisitions_ids

    # during reversal of payments of our custom adjustments(from account.move):
    # following function inheriting will do the rest:

    def button_cancel(self):
        res = super().button_cancel()

        for move in self:
            if move.all_money_requisitions_ids:
                adjustment_lines = self.env['money.requisition.adjustment.line'].search([
                    ('bill_id', '=', move.id)
                ])

                for adjustment in adjustment_lines:
                    requisition = adjustment.money_requisition_id
                    requisition.remaining_amount += adjustment.adjusted_amount

                    # Mark original adjustment as reversed and update amount
                    adjustment.write({
                        'is_reversed': True,
                        # 'adjusted_amount': 0,  # or keep original amount
                        'reversal_date': fields.Date.today()
                    })

                    # Create reversal record
                    self.env['money.requisition.adjustment.line'].create({
                        'money_requisition_id': requisition.id,
                        'bill_id': move.id,
                        'adjusted_amount': -adjustment.adjusted_amount,
                        'date': fields.Date.today(),
                        'is_reversal': True,
                        'original_adjustment_id': adjustment.id,
                    })

                    if requisition.remaining_amount > 0:
                        requisition.state = 'approved'
                    else:
                        requisition.state = 'closed'
        return res


