from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class AccountPaymentInherit(models.Model):
    _inherit = 'account.payment'

    # Fields
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        domain="['|', ('partner_id','=', partner_id), ('partner_id.parent_id','=', partner_id)]"
    )
    sale_order_name = fields.Char(
        string='Sales Order Name',
        related="sale_order_id.name",
        readonly=True
    )
    invoice_id = fields.Many2one(
        'account.move',
        string='Invoice',
        domain="[('id', 'in', invoice_ids_filtered)]"
    )

    invoice_amount = fields.Float(
        string="Invoice Amount",
        compute='_compute_invoice_amount',
        readonly=True,
        store=True
    )

    invoice_ids_filtered = fields.Many2many(
        'account.move',
        string="Available Invoices",
        compute='_compute_invoice_ids_filtered'
    )

    # Vendor payment fields
    purchase_order_id = fields.Many2one(
        'purchase.order',
        string='Purchase Order',
        domain="['|', ('partner_id','=', partner_id), ('partner_id.parent_id','=', partner_id)]"
    )
    purchase_order_name = fields.Char(
        string='Purchase Order Name',
        related="purchase_order_id.name",
        readonly=True
    )
    vendor_bill_id = fields.Many2one(
        'account.move',
        string='Vendor Bill',
        domain="[('id', 'in', vendor_bill_ids_filtered)]"
    )
    vendor_bill_amount = fields.Float(
        string="Bill Amount",
        compute='_compute_vendor_bill_amount',
        readonly=True,
        store=True
    )
    vendor_bill_ids_filtered = fields.Many2many(
        'account.move',
        string="Available Bills",
        compute='_compute_vendor_bill_ids_filtered'
    )

    # Computed fields and onchanges
    @api.depends('invoice_id')
    def _compute_invoice_amount(self):
        for payment in self:
            payment.invoice_amount = payment.invoice_id.amount_residual if payment.invoice_id else 0.0


    @api.depends('partner_id', 'sale_order_id')
    def _compute_invoice_ids_filtered(self):
        for payment in self:
            domain = [
                ('state', '=', 'posted'),
                ('payment_state', '!=', 'paid'),
                ('move_type', 'in', ['out_invoice', 'out_refund'])
            ]

            if payment.partner_id:
                domain.extend([
                    '|',
                    ('partner_id', '=', payment.partner_id.id),
                    ('partner_id.parent_id', '=', payment.partner_id.id)
                ])

            if payment.sale_order_id:
                domain.append(('invoice_origin', '=', payment.sale_order_id.name))

            payment.invoice_ids_filtered = self.env['account.move'].search(domain)

    @api.depends('vendor_bill_id')
    def _compute_vendor_bill_amount(self):
        for payment in self:
            payment.vendor_bill_amount = payment.vendor_bill_id.amount_residual if payment.vendor_bill_id else 0.0

    @api.depends('partner_id', 'purchase_order_id')
    def _compute_vendor_bill_ids_filtered(self):
        for payment in self:
            domain = [
                ('state', '=', 'posted'),
                ('payment_state', '!=', 'paid'),
                ('move_type', 'in', ['in_invoice', 'in_refund'])
            ]
            if payment.partner_id:
                domain.extend([
                    '|',
                    ('partner_id', '=', payment.partner_id.id),
                    ('partner_id.parent_id', '=', payment.partner_id.id)
                ])
            if payment.purchase_order_id:
                domain.append(('invoice_origin', '=', payment.purchase_order_id.name))
            payment.vendor_bill_ids_filtered = self.env['account.move'].search(domain)

    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        """Auto-select customer from selected Sales Order and reset invoice"""
        if self.sale_order_id:
            self.partner_id = self.sale_order_id.partner_id
            self.invoice_id = False

    @api.onchange('invoice_id')
    def _onchange_invoice_id(self):
        """Auto-select customer from selected Invoice and set invoice amount"""
        if self.invoice_id:
            self.partner_id = self.invoice_id.partner_id
            self.sale_order_id = self.env['sale.order'].search(
                [('name', '=', self.invoice_id.invoice_origin)],
                limit=1
            )

    @api.onchange('purchase_order_id')
    def _onchange_purchase_order_id(self):
        if self.purchase_order_id:
            self.partner_id = self.purchase_order_id.partner_id
            self.vendor_bill_id = False

    @api.onchange('vendor_bill_id')
    def _onchange_vendor_bill_id(self):
        if self.vendor_bill_id:
            self.partner_id = self.vendor_bill_id.partner_id
            self.purchase_order_id = self.env['purchase.order'].search(
                [('name', '=', self.vendor_bill_id.invoice_origin)],
                limit=1
            )

    # Business Logic
    def action_post(self):
        """Override action_post to handle automatic reconciliation for invoices and bills"""
        res = super(AccountPaymentInherit, self).action_post()

        for payment in self:
            # Handle customer invoice reconciliation
            if payment.invoice_id:
                payment_line = payment.move_id.line_ids.filtered(
                    lambda line: line.account_id.account_type == 'asset_receivable'
                                 and line.partner_id == payment.partner_id
                )
                invoice_line = payment.invoice_id.line_ids.filtered(
                    lambda line: line.account_id.account_type == 'asset_receivable'
                                 and line.partner_id == payment.partner_id
                )
                if payment_line and invoice_line:
                    (payment_line + invoice_line).reconcile()

        return res

    def action_validate(self):
        for payment in self:
            if payment.vendor_bill_id:
                payment.state = 'in_process'  # Ensure the payment is posted
                payment_line = payment.move_id.line_ids.filtered(
                    lambda line: line.account_id.account_type == 'liability_payable'
                                 and line.partner_id == payment.partner_id
                )
                bill_line = payment.vendor_bill_id.line_ids.filtered(
                    lambda line: line.account_id.account_type == 'liability_payable'
                                 and line.partner_id == payment.partner_id
                )
                if payment_line and bill_line:
                    (payment_line + bill_line).reconcile()

        return super(AccountPaymentInherit, self).action_validate()


