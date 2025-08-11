from odoo import fields, models, api, _


class RFQWizard(models.TransientModel):
    _name = "purchase.requisition.wizard"
    _description = "PR Wizard"

    purchase_requisition_ids = fields.Many2many(
        "requisition.master", string="Purchase Requisition"
    )
    pr_wizard_line_ids = fields.One2many(
        "purchase.requisition.line.wizard", "rfq_wizard_id"
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
    )

    def generate_rfq(self):
        """Generate RFQ Wizard action"""
        # Prepare lines from all requisitions
        rfq_lines = []
        for req in self:
            rfq_lines.extend([(0, 0, {
                'requisition_id': line.requisition_id.id,
                'requisition_line_id': line.requisition_line_id.id,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_uom_qty,
                'uom_id': line.uom_id.id,
                'unit_price': line.unit_price,
                'price_subtotal': line.price_subtotal,
                'specification': line.product_id.name,
                'remarks': line.remarks,
            }) for line in req.pr_wizard_line_ids])

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate RFQ'),
            'res_model': 'request.for.quotation',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_requisition_master_ids': self.purchase_requisition_ids.ids,
                # "default_purchase_payment_type": self.purchase_payment_type,
                'default_company_id': self.company_id.id,
                'default_line_ids': rfq_lines,
            }
        }


class RFQWizardLine(models.TransientModel):
    _name = "purchase.requisition.line.wizard"
    _description = "PR Line Wizard"

    rfq_wizard_id = fields.Many2one("purchase.requisition.wizard", "RFQ Wizard")
    requisition_id = fields.Many2one("requisition.master", string="Purchase Requisition")
    requisition_line_id = fields.Many2one("requisition.product.service", string="Purchase Requisition Line")
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product",
        required=True,
        ondelete="restrict",
    )
    product_uom_qty = fields.Float(string="Quantity", required=True)
    uom_id = fields.Many2one(
        comodel_name="uom.uom", string="Unit of Measure", store=True
    )
    unit_price = fields.Float(string="Unit Price", default=1.0)
    price_subtotal = fields.Float(string="Subtotal")
    remarks = fields.Text(string="Remarks")
    specification = fields.Text(string="Specification")
    on_hand_qty = fields.Float(
        string="On Hand Quantity (Project)", digits="Product Unit of Measure"
    )

    @api.onchange('product_uom_qty', 'unit_price')
    def _compute_price_subtotal(self):
        for rec in self:
            if rec.product_uom_qty and rec.unit_price:
                rec.price_subtotal = rec.product_uom_qty * rec.unit_price