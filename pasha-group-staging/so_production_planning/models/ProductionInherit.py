from openpyxl.styles.builtins import total

from odoo import models, fields, api

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    so_planning_id = fields.Many2one('so.production.planning', string='Production Planning')
    planning_line_ids = fields.One2many(
        'so.production.planning.line',
        'mrp_id',
        string='Planning Lines'
    )

    allowed_product_ids = fields.Many2many(
        'product.product',
        string='Allowed Products',
        compute='_compute_allowed_products',
        store=False
    )
    daily_production_ids = fields.One2many(
        'daily.production.line',
        'mrp_id',
        string='Daily Production Lines'
    )

    is_planned = fields.Boolean(default=False)

    @api.depends('so_planning_id')
    def _compute_allowed_products(self):
        for record in self:
            if record.so_planning_id:
                products = record.so_planning_id.planned_product_ids.mapped('product_id')
                record.allowed_product_ids = products if products else self.env['product.product']
            else:
                record.allowed_product_ids = self.env['product.product'].search([])

    @api.onchange('product_id')
    def _onchange_so_product_id(self):
        self.planning_line_ids = False
        total_qty = 0
        if self.so_planning_id:
            # Create new planning lines based on the selected planning
            lines = []
            for line in self.so_planning_id.planning_line_ids:
                if self.product_id == line.product_id:
                    lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        'target_quantity': line.target_quantity,
                        'from_date': line.from_date,
                        'to_date': line.to_date,
                        'remarks': line.remarks,
                        'planning_id': line.planning_id.id,
                    }))
                    total_qty += line.target_quantity
            self.planning_line_ids = lines
            self.product_qty = total_qty

    def action_split_with_planning(self):
        self.ensure_one()
        self.is_planned = True
        # Create standard split wizard
        wizard = self.env['mrp.production.split'].create({
            'production_id': self.id,
        })

        # Pre-populate with planning lines data
        split_lines = []
        for line in self.planning_line_ids:
            split_lines.append((0, 0, {
                'quantity': line.target_quantity,
                'date': line.from_date or fields.Datetime.now(),
                'user_id': self.user_id.id,
            }))

        wizard.write({
            'counter': len(split_lines) if split_lines else 2,
            'production_detailed_vals_ids': split_lines
        })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Split Manufacturing Order',
            'res_model': 'mrp.production.split',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }


class DailyProductionLine(models.Model):
    _name = 'daily.production.line'
    _description = 'Daily Production Lines'

    mrp_id = fields.Many2one('mrp.production', string='MRP Reference', ondelete='cascade')

    date = fields.Date(string='Date')
    quantity = fields.Float(string='Quantity', required=True, default=0)
    remarks = fields.Text(string='Remarks')

