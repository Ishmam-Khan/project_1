from odoo import fields, models, api, _
from odoo.exceptions import UserError


class POWizard(models.TransientModel):
    _name = "purchase.order.wizard"
    _description = "PO Wizard"

    cs_id = fields.Many2one('comparative.statement', string="Comparative Statement")
    cs_line_ids = fields.Many2many("comparative.statement.line", string="Comparative Statement Lines")
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
    )
    purchase_payment_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase'),
            ('local_purchase', 'Local Purchase')
        ], string="Purchase Type",
        default="cash_purchase", required=True
    )
    is_pp_type_change = fields.Boolean(
        string="Is Purchase Type default",
        default=True,
        help="""If select multiple PR items purchase_payment_type can change.
        else purchase_payment_type field will be readonly.""")

    def generate_po(self):
        self.ensure_one()
        po_line = []
        for record in self.cs_line_ids:
            if not record.quotation_order_id or not record.partner_id:
                raise UserError(_("Please select a vendor for approval!"))
            po_line.extend([
                (
                    0, 0, {
                        "product_id": line.product_id.id,
                        "product_uom": line.uom_id.id,
                        "product_qty": line.quantity,
                        "price_unit": line.unit_price,
                        "price_subtotal": line.price_subtotal,
                        "requisition_id": line.purchase_requisition_id.id,
                        "requisition_line_id": line.pr_line_id.id,
                    },
                )
                for line in record.quotation_order_id.quotation_line_ids
            ])
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Order'),
            'res_model': 'purchase.order',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                "default_rfq_id": self.cs_line_ids.rfq_id.id,
                "default_partner_id": self.cs_line_ids.partner_id.id,
                "default_origin": self.cs_line_ids.quotation_order_id.name,
                "default_qo_id": self.cs_line_ids.quotation_order_id.id,
                "default_purchase_payment_type": self.purchase_payment_type,
                # "default_vat_and_tax": self.cs_line_ids.quotation_order_id.vat_and_tax,
                # "default_payment_terms": self.cs_line_ids.quotation_order_id.payment_terms,
                "default_requisition_master_ids": self.cs_line_ids.rfq_id.requisition_master_ids.ids,
                "default_comparative_statement_id": self.cs_id.id,
                "default_company_id": self.company_id.id,
                "default_order_line": po_line,
            }
        }