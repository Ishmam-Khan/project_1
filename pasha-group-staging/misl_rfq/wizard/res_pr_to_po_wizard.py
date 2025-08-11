from openpyxl.styles.builtins import currency

from odoo import fields, models, api, _


class PRToPOWizard(models.TransientModel):
    _name = "res.purchase.order.wizard"
    _description = "PO Wizard"

    purchase_requisition_ids = fields.Many2many(
        "requisition.master", string="Purchase Requisition"
    )
    po_wizard_line_ids = fields.One2many(
        "res.purchase.order.line.wizard", "po_wizard_id"
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
    )
    currency_id = fields.Many2one(
        'res.currency', string='Currency', readonly=False)

    def generate_po(self):
        """Generate purchase orders based on the selected requisitions."""
        self.ensure_one()
        po_datas = {}
        created_po_ids = []

        for line in self.po_wizard_line_ids:
            payment_type = line.payment_type
            currency_type = line.purchase_currency_type
            partner_id = line.qo_partner_id.id
            key = (partner_id, payment_type, currency_type)

            if key not in po_datas:
                po_datas[key] = {
                    'partner_id': partner_id,
                    'requisition_master_ids': self.purchase_requisition_ids.ids,
                    'payment_type': payment_type,  # Now used for purchase_payment_type
                    'currency_type': currency_type,  # purchase_currency_type
                    'order_line': []
                }

            po_datas[key]['order_line'].append({
                'requisition_id': line.requisition_id.id,
                'requisition_line_id': line.requisition_line_id.id,
                'product_id': line.product_id.id,
                'product_qty': line.product_qty,
                'product_uom': line.product_uom.id,
                'price_unit': line.price_unit,
                'price_subtotal': line.price_subtotal,
            })
        for po_data in po_datas.values():
            currency_id = self.currency_id.id if po_data[
                'currency_type'] == 'foreign_purchase' else self.env.company.currency_id.id

            po = self.env['purchase.order'].create([{
                'partner_id': po_data['partner_id'],
                'requisition_master_ids': [(6, 0, po_data['requisition_master_ids'])],
                'purchase_payment_type': po_data['payment_type'],
                'currency_id': currency_id,
                'purchase_process': po_data['currency_type'],
                'local_currency': 1.0 if po_data['currency_type'] == 'foreign_purchase' else False,
                'order_line': [(0, 0, line) for line in po_data['order_line']],
            }])
            created_po_ids.append(po.id)

        # Return action to show created purchase orders
        action = {
            'name': 'Purchase Orders',
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('id', 'in', created_po_ids)],
            'context': {'create': False},  # Prevent creating new records from view
        }

        return action


class RFQWizardLine(models.TransientModel):
    _name = "res.purchase.order.line.wizard"
    _description = "PO Line Wizard"

    po_wizard_id = fields.Many2one("res.purchase.order.wizard", "PO Wizard")
    requisition_id = fields.Many2one("requisition.master", string="Purchase Requisition")
    requisition_line_id = fields.Many2one("requisition.product.service", string="Purchase Requisition Line")
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product",
        required=True,
        ondelete="restrict",
    )
    product_qty = fields.Float(string="Quantity", required=True)
    product_uom = fields.Many2one(
        comodel_name="uom.uom", string="Unit of Measure", store=True
    )
    price_unit = fields.Float(string="Unit Price", default=1.0)
    price_subtotal = fields.Float(string="Subtotal")
    payment_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase'),
            ('local_purchase', 'Local Purchase')
        ], string="Payment Type", default='local_purchase')
    qo_partner_id = fields.Many2one('res.partner', string="Selected Vendor")
    purchase_currency_type = fields.Selection(
        [
            ('local_purchase', 'Local Purchase'),
            ('foreign_purchase', 'Foreign Purchase')
        ], string="Purchase Currency Types", default="local_purchase"
    )

    @api.onchange('product_qty', 'price_unit')
    def _onchange_price_subtotal(self):
        for rec in self:
            rec.price_subtotal = rec.product_qty * rec.price_unit
