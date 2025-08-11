from odoo import models, fields, api, _
from odoo.exceptions import UserError

class AccountPaymentInherit(models.Model):
    _inherit = 'account.payment'

    def action_cancel(self):
        # Call original cancel method first
        res = super().action_cancel()

        for payment in self:
            # Get all reconciled account moves (Odoo 18 compatible)
            # reconciled_moves = payment.mapped('move_line_ids.matched_debit_ids.debit_move_id.move_id') | \
            #                    payment.mapped('move_line_ids.matched_credit_ids.credit_move_id.move_id')

            reconciled_moves = payment.invoice_ids

            for move in reconciled_moves:
                if move.all_money_requisitions_ids:
                    adjustment_lines = self.env['money.requisition.adjustment.line'].search([
                        ('bill_id', '=', move.id)
                    ])

                    for adjustment in adjustment_lines:
                        requisition = adjustment.money_requisition_id
                        requisition.remaining_amount += adjustment.adjusted_amount

                        if requisition.remaining_amount > 0:
                            requisition.state = 'disbursed'
                        else:
                            requisition.state = 'closed'

                        adjustment.write({
                            'is_reversed': True,
                            # 'adjusted_amount': 0,  # or keep original amount
                            'reversal_date': fields.Date.today()
                        })
                        # Create reversal entry
                        self.env['money.requisition.adjustment.line'].create({
                            'money_requisition_id': requisition.id,
                            'bill_id': move.id,
                            'adjusted_amount': -adjustment.adjusted_amount,
                            'date': fields.Date.today(),
                            'is_reversal': True,
                            'original_adjustment_id': adjustment.id,
                        })
        return res
