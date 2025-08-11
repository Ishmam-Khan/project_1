from odoo import models, fields, api, _
from odoo.exceptions import UserError

class MoSelectionWizard(models.TransientModel):
    _name = 'mo.selection.wizard'
    _description = 'Select Products to Manufacture'

    planning_id = fields.Many2one(
        'so.production.planning',
        string='Production Planning',
        required=True
    )
    product_ids = fields.Many2many(
        'product.product',
        string='Products to Manufacture'
    )

    allowed_product_ids = fields.Many2many(
        'product.product',
        compute='_compute_allowed_products',
        string='Allowed Products'
    )

    @api.depends('planning_id')
    def _compute_allowed_products(self):
        for wizard in self:
            wizard.allowed_product_ids = self.planning_id.planned_product_ids.mapped('product_id')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('active_id'):
            res['planning_id'] = self.env.context['active_id']
        return res

    @api.onchange('planning_id')
    def _onchange_planning_id(self):
        if self.planning_id:
            product_ids = self.planning_id.planning_line_ids.mapped('product_id').ids
            return {'domain': {'product_ids': [('id', 'in', product_ids)]}}
        return {'domain': {'product_ids': []}}

    def action_confirm(self):
        self.ensure_one()
        if not self.product_ids:
            raise UserError(_("Please select at least one product to create Manufacturing Orders."))

        mo_list = []
        for product in self.product_ids:
            # Get all planning lines for this product
            planning_lines = self.planning_id.planning_line_ids.filtered(
                lambda l: l.product_id == product
            )
            planned_products = self.planning_id.planned_product_ids.filtered(
                lambda l: l.product_id == product
            )

            if not planning_lines:
                continue

            # Create MO with aggregated data
            mo = self.env['mrp.production'].create({
                'product_id': product.id,
                'product_qty': sum(planned_products.mapped('quantity')),
                'product_uom_id': product.uom_id.id,
                'origin': f"{self.planning_id.name}/{self.planning_id.sale_order_id.name}",
                'date_start': min(planning_lines.mapped('from_date')),
                'so_planning_id': self.planning_id.id,
            })

            # Link planning lines to MO
            planning_lines.write({'mrp_id': mo.id})
            mo.planning_line_ids = planning_lines

            mo_list.append(mo.id)

        if not mo_list:
            return {'type': 'ir.actions.act_window_close'}

        if len(mo_list) == 1:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'mrp.production',
                'view_mode': 'form',
                'res_id': mo_list[0],
                'target': 'current',
            }
        else:
            return {
                'name': 'Manufacturing Orders',
                'type': 'ir.actions.act_window',
                'res_model': 'mrp.production',
                'view_mode': 'list,form',
                'domain': [('id', 'in', mo_list)],
                'target': 'current',
            }