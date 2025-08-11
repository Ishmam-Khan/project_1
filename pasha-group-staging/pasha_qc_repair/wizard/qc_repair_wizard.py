from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class QCRepairWizard(models.TransientModel):
    _name = 'qc.repair.wizard'
    _description = 'Quality Check Repair Wizard'

    quality_check_id = fields.Many2one('quality.check', required=True)
    product_id = fields.Many2one('product.product', required=True)
    qty_repair = fields.Float('Repairable Quantity', required=True)
    actual_failed_qty = fields.Float('Failed Actual Quantity', required=True)
    # location_id = fields.Many2one('stock.location', required=True)

    @api.constrains('qty_repair')
    def _check_qty(self):
        for repair_wizard in self:
            if repair_wizard.qty_repair <= 0:
                raise ValidationError("Repairable Quantity must be greater than zero.")
            elif repair_wizard.qty_repair > repair_wizard.actual_failed_qty:
                raise ValidationError(_("Input Failed quantity can't be greater than actual failed quantity."))

    def action_create_repair(self):
        self.ensure_one()
        qc = self.quality_check_id

        repair = self.env['repair.order'].create({
            'product_id': self.product_id.id,
            'product_qty': self.qty_repair,
            # 'location_id': self.location_id.id,
            'lot_id': qc.lot_id.id,
            'partner_id': qc.partner_id.id if hasattr(qc, 'partner_id') else False,
            # 'origin': f"QC: {qc.name or 'Unnamed'}",
        })

        qc.repair_id = repair.id
        qc.custom_state = 'on_repair'
        qc.quality_state = 'none'

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'repair.order',
            'res_id': repair.id,
            'view_mode': 'form',
            'target': 'current',
        }
