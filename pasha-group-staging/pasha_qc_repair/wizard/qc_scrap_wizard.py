from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class QCScrapWizard(models.TransientModel):
    _name = 'qc.scrap.wizard'
    _description = 'QC Scrap Wizard'

    quality_check_id = fields.Many2one('quality.check', required=True)
    product_id = fields.Many2one('product.product', required=True)
    # location_id = fields.Many2one('stock.location', required=True)
    failed_qty = fields.Float('Failed Quantity', required=True)
    actual_failed_qty = fields.Float('Actual Failed Quantity')
    picking_id = fields.Many2one('stock.picking', string='Picking', related='quality_check_id.picking_id', store=True)

    @api.constrains('failed_qty')
    def _check_qty(self):
        for wizard in self:
            if wizard.failed_qty <= 0:
                raise ValidationError(_("Failed quantity must be greater than zero."))
            elif wizard.failed_qty > wizard.actual_failed_qty:
                raise ValidationError(_("Input Failed quantity can't be greater than actual failed quantity."))

    def action_confirm_scrap(self):
        self.ensure_one()
        qc = self.quality_check_id

        scap_items = self.env['stock.scrap'].create({
            'product_id': self.product_id.id,
            'store_picking_id': self.picking_id.id if qc.picking_id else False,
            # 'product_uom_id': qc.product_uom_id.id,
            # 'location_id': self.location_id.id,
            'scrap_qty': self.failed_qty,
            'origin': f"Quality Check #{qc.name}",
            'company_id': qc.company_id.id,
        })
        qc.custom_state = 'on_scrap'
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'stock.scrap',
            'res_id': scap_items.id,
            'view_mode': 'form',
            'target': 'current',
        }

