from odoo import api, models, fields, _
from odoo.exceptions import ValidationError


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    custom_state = fields.Selection([
        ('on_scrap', 'On Scrap'),
        ('scrap', 'Scrap'),
        ('on_repair', 'On Repair'),
        ('repaired', 'Repaired'),
    ], string='Repair Status', default=False)

    scrap_order_count = fields.Integer(string="Scrap Order Count", compute="_compute_scrap_order_count",)
    repair_order_count = fields.Integer(string="Repair Order Count", compute="_compute_repair_order_count")

    def _compute_scrap_order_count(self):
        for rec in self:
            rec.scrap_order_count = self.env['stock.scrap'].sudo().search_count([
                ('quality_check_id', '=', rec.id)
            ])

    def _compute_repair_order_count(self):
        for rec in self:
            rec.repair_order_count = self.env['repair.order'].sudo().search_count([
                ('quality_check_id', '=', rec.id)
            ])

    def action_view_scrap_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Scrap Orders',
            'view_mode': 'list,form',
            'res_model': 'stock.scrap',
            'domain': [('quality_check_id', '=', self.id)],
            'context': {'default_quality_check_id': self.id,
                        'create': False
                        },
        }

    def action_repair_orders_view(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Repair Orders',
            'view_mode': 'list,form',
            'res_model': 'repair.order',
            'domain': [('quality_check_id', '=', self.id)],
            'context': {'default_quality_check_id': self.id,
                        'create': False
                        },
        }

    def action_create_custom_repair(self):
        self.ensure_one()

        if not self.lot_id:
            # No lot: open repair wizard
            return {
                'type': 'ir.actions.act_window',
                'name': _('Create Repair'),
                'res_model': 'qc.repair.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_quality_check_id': self.id,
                    'default_product_id': self.product_id.id,
                    'default_failed_qty': self.qty_line,
                    'default_qty_repair': self.qty_line,
                    'default_actual_failed_qty': self.qty_line,
                    # 'default_location_id': self.picking_id.location_id.id,
                },
            }

        else:
            # Lot exists: create repair.order directly
            repair = self.env['repair.order'].create({
                'product_id': self.product_id.id,
                'product_qty': self.qty_line,
                'lot_id': self.lot_id.id,
                'picking_id': self.picking_id.id if self.picking_id else False,
                # 'location_id': self.picking_id.location_id.id,
                # 'origin': f"Quality Check #{self.name or self.id}",
                # 'quality_check_todo': True,
                'product_location_src_id': self.picking_id.location_id.id,
                'product_location_dest_id': self.picking_id.location_dest_id.id,
                'company_id': self.company_id.id,
            })

            self.custom_state = 'on_repair'
            self.quality_state = 'none'
            self.repair_id = repair.id  # assuming this field exists on quality.check

            return {
                'type': 'ir.actions.act_window',
                'res_model': 'repair.order',
                'res_id': repair.id,
                'view_mode': 'form',
                'target': 'current',
            }

    def action_on_scrap(self):
        self.ensure_one()

        if not self.lot_id:
            # No lot: open wizard to input failed qty
            return {
                'type': 'ir.actions.act_window',
                'name': _('Scrap Quantity'),
                'res_model': 'qc.scrap.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_quality_check_id': self.id,
                    'default_product_id': self.product_id.id,
                    'default_failed_qty': self.qty_line,
                    'default_actual_failed_qty': self.qty_line,
                    # 'default_location_id': self.picking_id.location_id.id,
                }
            }
        else:
            # Lot exists: create stock.scrap directly
            scrap = self.env['stock.scrap'].create({
                'product_id': self.product_id.id,
                'lot_id': self.lot_id.id,
                'quality_check_id': self.id,
                'picking_id': False,
                'store_picking_id': self.picking_id.id if self.picking_id else False,
                # 'product_uom_id': self.product_uom_id.id,
                # 'location_id': self.picking_id.location_id.id,
                'scrap_qty': self.qty_line,
                'origin': f"Quality Check #{self.name}",
                'company_id': self.company_id.id,
            })
            self.custom_state = 'on_scrap'
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'stock.scrap',
                'res_id': scrap.id,
                'view_mode': 'form',
                'target': 'current',
            }


class StockScrap(models.Model):
    _inherit = 'stock.scrap'

    quality_check_id = fields.Many2one('quality.check', string="Quality Check")
    store_picking_id = fields.Many2one('stock.picking', string="Picking")

    def action_validate(self):
        res = super(StockScrap, self).action_validate()
        if self.quality_check_id:
            self.quality_check_id.custom_state = 'scrap'
            self.quality_check_id.unlink()  # Delete the quality_check_id record
        StockMoveLine = self.env['stock.move.line']
        if self.lot_id:
            ready_move_lines = StockMoveLine.search([
                ('picking_id', '=', self.store_picking_id.id),
                ('product_id', '=', self.product_id.id),
                ('lot_id', '=', self.lot_id.id),
                ('state', '!=', 'done'),
            ])
            for move_line in ready_move_lines:
                move_line.lot_id = False
                move_line.move_id._onchange_lot_ids()
        else:
            ready_move_lines = StockMoveLine.search([
                ('picking_id', '=', self.store_picking_id.id),
                ('product_id', '=', self.product_id.id),
                ('state', '!=', 'done'),
            ])

            for line in ready_move_lines:
                print(line)

            failed_lines = ready_move_lines.filtered(lambda l: l.check_state == 'no_checks')
            if failed_lines:
                for line in failed_lines:
                    line.quantity = line.quantity - self.scrap_qty
                    line.move_id._onchange_lot_ids()


        return res

class RepairOrder(models.Model):
    _inherit = 'repair.order'

    quality_check_id = fields.Many2one('quality.check', string="QC Check Ref")
    parts_location_id = fields.Many2one(required=False)
    recycle_location_id = fields.Many2one(required=False)


class StockPikingInherit(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        res = super(StockPikingInherit, self).button_validate()
        for picking in self:
            # Only require all quality checks to pass for delivery pickings
            if picking.picking_type_id.code == 'outgoing':
                if picking.check_ids and not all(qc.quality_state == 'pass' for qc in picking.check_ids):
                    raise ValidationError(_('All quality checks must be passed before validation.'))
        return res