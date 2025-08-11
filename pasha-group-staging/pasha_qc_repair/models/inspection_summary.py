from odoo import api, models, fields, _
from odoo.exceptions import ValidationError


class InspectionSummary(models.Model):
    _inherit = 'stock.picking'

    inspection_line_ids = fields.One2many(
        'stock.picking.inspection.line', 'sale_stock_picking_id',
        string="Inspection Summary Lines"
    )

    def action_confirm(self):
        res = super().action_confirm()

        for order in self:
            inspection_lines = []
            for line in order.move_ids_without_package:
                if line.product_id:
                    inspection_lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.product_uom_qty,
                        'quantity': line.quantity,
                        'uom_id': line.product_uom.id,
                    }))
            if inspection_lines:
                order.inspection_line_ids = [(5, 0, 0)] + inspection_lines
        return res


class StockPickingInspectionLine(models.Model):
    _name = 'stock.picking.inspection.line'
    _description = 'Sale Order Inspection Line'

    sale_stock_picking_id = fields.Many2one('stock.picking', string="Sale Order", ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    product_uom_qty = fields.Float(string="Ordered Quantity")
    quantity = fields.Float(string="Received Quantity")
    inspected_pass_qty = fields.Float(string="Inspected Pass", compute="_compute_inspected_pass_qty", store=True)
    inspected_fail_qty = fields.Float(string="Inspected Fail", compute="_compute_inspected_fail_qty", store=True)
    uom_id = fields.Many2one('uom.uom', string="Unit of Measure")

    @api.depends('sale_stock_picking_id', 'product_id')
    def _compute_inspected_pass_qty(self):
        for line in self:
            line.inspected_pass_qty = 0.0
            if line.sale_stock_picking_id and line.product_id:
                passed_checks = self.env['quality.check'].search([
                    ('picking_id', '=', line.sale_stock_picking_id.id),
                    ('product_id', '=', line.product_id.id),
                    ('quality_state', '=', 'pass'),
                ])
                line.inspected_pass_qty = sum(passed_checks.mapped('qty_line'))

    @api.depends('sale_stock_picking_id', 'product_id')
    def _compute_inspected_fail_qty(self):
        for line in self:
            line.inspected_fail_qty = 0.0
            if line.sale_stock_picking_id and line.product_id:
                passed_checks = self.env['quality.check'].search([
                    ('picking_id', '=', line.sale_stock_picking_id.id),
                    ('product_id', '=', line.product_id.id),
                    ('quality_state', '=', 'fail'),
                ])
                line.inspected_fail_qty = sum(passed_checks.mapped('qty_line'))


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    def do_pass(self):
        res = super(QualityCheck, self).do_pass()

        for check in self:
            if check.picking_id and check.product_id:
                inspection_lines = self.env['stock.picking.inspection.line'].search([
                    ('sale_stock_picking_id', '=', check.picking_id.id),
                    ('product_id', '=', check.product_id.id),
                ])

                inspection_lines._compute_inspected_pass_qty()
                inspection_lines._compute_inspected_fail_qty()

        return res

    def do_fail(self):
        res = super(QualityCheck, self).do_fail()

        for check in self:
            if check.picking_id and check.product_id:
                inspection_lines = self.env['stock.picking.inspection.line'].search([
                    ('sale_stock_picking_id', '=', check.picking_id.id),
                    ('product_id', '=', check.product_id.id),
                ])

                inspection_lines._compute_inspected_fail_qty()
                inspection_lines._compute_inspected_pass_qty()

        return res
