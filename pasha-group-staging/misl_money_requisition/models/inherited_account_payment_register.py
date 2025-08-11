from email.policy import default

from odoo import api, models, fields, _
from odoo.exceptions import UserError


class InheritedAccountPayRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    all_money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
    )
    remaining_money_amount = fields.Integer(string='Total Remaining Money Amount',
                                            compute='_compute_remaining_money_amount',
                                            store=True)

    iou_journal_id = fields.Many2one(
        related="all_money_requisitions_ids.iou_journal_id",
        string='IOU Journal',
        domain="[('type', 'in', ('general', 'purchase'))]",
        required=True,
    )

    available_money_requisition_ids = fields.Many2many(
        'money.requisition',
        compute='_compute_available_money_requisition_ids',
        store=False
    )
    purchase_requisition_type = fields.Selection(
        [('cash_purchase', 'Cash Purchase'), ('credit_purchase', 'Credit Purchase'),
         ('local_purchase', 'Local Purchase')], string="Purchase Type",
        default="local_purchase", required=True)

    move_type = fields.Selection(
        selection=[
            ('entry', 'Journal Entry'),
            ('out_invoice', 'Customer Invoice'),
            ('out_refund', 'Customer Credit Note'),
            ('in_invoice', 'Vendor Bill'),
            ('in_refund', 'Vendor Credit Note'),
            ('out_receipt', 'Sales Receipt'),
            ('in_receipt', 'Purchase Receipt'),
        ],
        string='Type',
        readonly=True,
        index=True,
        default="entry",
    )
    has_money_requisition = fields.Boolean(string='Has Money Requisition', default=False)

    @api.depends('journal_id')
    def _compute_available_money_requisition_ids(self):
        for rec in self:
            move = self.env['account.move'].browse(self._context.get('active_id'))
            non_filtered_mr = non_filtered_mr = self.env['money.requisition'].search([
                ('state', '=', 'disbursed'),
                ('remaining_amount', '>', 0),
                ('iou_journal_id', '=', rec.journal_id.id)
            ]).ids

            if move:
                # rec.available_money_requisition_ids = move.all_money_requisitions_ids.filtered(
                #     lambda
                #         r: r.state == 'disbursed' and r.remaining_amount > 0 and r.iou_journal_id.id == rec.journal_id.id).ids
                #
                rec.available_money_requisition_ids = non_filtered_mr
            else:
                rec.available_money_requisition_ids = False

    @api.onchange('journal_id')
    def _onchange_journal_id(self):
        move = self.env['account.move'].browse(self._context.get('active_id'))
        if move and self.journal_id:
            self.all_money_requisitions_ids = move.all_money_requisitions_ids.filtered(
                lambda r: r.iou_journal_id.id == self.journal_id.id and
                          r.state == 'disbursed' and
                          r.remaining_amount > 0
            )
        else:
            self.all_money_requisitions_ids = [(5, 0, 0)]

    @api.depends('all_money_requisitions_ids.remaining_amount')
    def _compute_remaining_money_amount(self):
        for rec in self:
            rec.remaining_money_amount = sum(rec.all_money_requisitions_ids.mapped('remaining_amount'))

    @api.model
    def _get_batch_available_journals(self, batch_result):
        journals = super(InheritedAccountPayRegister, self)._get_batch_available_journals(batch_result)

        active_id = self.env.context.get('active_id')
        move_id = self.env['account.move'].browse(active_id)
        self.purchase_requisition_type = move_id.purchase_requisition_type
        self.move_type = move_id.move_type
        if self.purchase_requisition_type == 'local_purchase':
            journals = journals.filtered(lambda r: r.is_local_purchase)
        return journals

    def action_create_payments(self):
        res = super(InheritedAccountPayRegister, self).action_create_payments()

        created_payment = self.env['account.payment'].search(
            [('payment_reference', '=', self.communication),
             ('journal_id', '=', self.journal_id.id)],
            order='id desc',
            limit=1
        )

        for bill in self:
            if bill.all_money_requisitions_ids:
                if sum(bill.all_money_requisitions_ids.mapped('remaining_amount')) < bill.amount:
                    raise UserError(_("Bill Amount Can't  be greater than the Remaining Amount of Money Requisitions"))

                total_bill_amount = bill.amount

                remaining_to_adjust = total_bill_amount

                for requisition in bill.all_money_requisitions_ids.sorted(lambda r: r.id):
                    if remaining_to_adjust <= 0:
                        break

                    requisition_remaining = requisition.remaining_amount

                    if requisition_remaining <= 0:
                        continue

                    # Decide how much to adjust from this requisition
                    adjust_amount = min(requisition_remaining, remaining_to_adjust)

                    # Optional: mark this requisition as adjusted if fully consumed
                    self.env['money.requisition.adjustment.line'].create({
                        'money_requisition_id': requisition.id,
                        'bill_id': self._context.get('active_id'),  # bill/account.move
                        'payment_id': created_payment.id,
                        'adjusted_amount': adjust_amount,
                        'date': fields.Date.today()
                    })

                    self.env['money.requisition'].write({
                        'state': 'adjusted',
                    })

                    # remaining 0: state(Pasha-MR) closed
                    if requisition.remaining_amount <= 0:
                        requisition.remaining_amount = 0  # force zero (avoid negative)
                        requisition.state = 'closed'
                        # requisition.adjustment_date = fields.Date.today()

                    remaining_to_adjust -= adjust_amount  # Deduct from remaining bill amount

        return res
