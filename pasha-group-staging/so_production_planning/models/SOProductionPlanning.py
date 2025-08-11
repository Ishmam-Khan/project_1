from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import timedelta

class SOProductionPlanning(models.Model):
    _name = 'so.production.planning'
    _description = 'Sales Order Production Planning'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Reference',
        default='New',
        readonly=True,
        tracking=True
    )
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        required=True,
        tracking=True
    )
    project_id = fields.Many2one(
        'project.project',
        string="Project"
    )
    date = fields.Date(
        string='Plan Date',
        default=fields.Date.today,
        tracking=True
    )
    user_id = fields.Many2one(
        'res.users',
        string='Planner',
        default=lambda self: self.env.user,
        tracking=True
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('done', 'Done'),
        ('cancel', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)

    planned_product_ids = fields.One2many('so.production.planning.product', 'so_planning_id', string='Planned Products')

    planning_line_ids = fields.One2many(
        'so.production.planning.line',
        'planning_id',
        string='Planning Lines'
    )

    mo_count = fields.Integer(
        string='Manufacturing Orders',
        compute='_compute_mo_count',
        store=True
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
        index=True
    )

    @api.depends('planning_line_ids.mrp_id')
    def _compute_mo_count(self):
        for planning in self:
            # Get unique MOs from planning lines
            mo_ids = planning.planning_line_ids.mapped('mrp_id').ids
            planning.mo_count = len(set(mo_ids))

    def action_view_mrp_orders(self):
        self.ensure_one()
        mo_ids = self.planning_line_ids.mapped('mrp_id').ids
        return {
            'name': 'Manufacturing Orders',
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.production',
            'view_mode': 'list,form',
            'domain': [('id', 'in', mo_ids)],
            'target': 'current',

        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('so.production.planning') or 'New'
        return super().create(vals_list)

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_draft(self):
        self.write({'state': 'draft'})

    # def action_create_mo(self):
    #     mo_list = []
    #     for line in self.planning_line_ids:
    #         mo = self.env['mrp.production'].create({
    #             'product_id': line.product_id.id,
    #             'product_qty': line.target_quantity,
    #             'product_uom_id': line.product_id.uom_id.id,
    #             'origin': f"{self.name}/{self.sale_order_id.name}",
    #             'date_start': line.date or fields.Datetime.now(),
    #         })
    #         mo_list.append(mo.id)
    #     return {
    #         'name': 'Manufacturing Orders',
    #         'type': 'ir.actions.act_window',
    #         'res_model': 'mrp.production',
    #         'view_mode': 'list,form',
    #         'domain': [('id', 'in', mo_list)],
    #     }

    def action_create_mo(self):
        return {
            'name': 'Select Products to Manufacture',
            'type': 'ir.actions.act_window',
            'res_model': 'mo.selection.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_planning_id': self.id, 'default_project_id': self.project_id.id},
        }

    @api.onchange('sale_order_id')
    def _onchange_sale_order(self):
        self.planning_line_ids = False
        self.planned_product_ids = False
        if self.sale_order_id:
            self.project_id = self.sale_order_id.project_id
            lines = []
            product_lines = []
            for sol in self.sale_order_id.order_line.filtered(
                    lambda l: l.product_id.type in ['consu',] and l.product_id.bom_ids
            ):
                # lines.append((0, 0, {
                #     'product_id': sol.product_id.id,
                #     'target_quantity': sol.product_uom_qty,
                #     'initial_quantity': sol.product_uom_qty,
                #     'from_date': self.date,
                #     'to_date': self.date,
                #     'remarks': sol.name,
                # }))
                product_lines.append((0, 0, {
                    'product_id': sol.product_id.id,
                    'quantity': sol.product_uom_qty,
                    'uom_id': sol.product_uom.id,
                }))
            # self.planning_line_ids = lines
            self.planned_product_ids = product_lines


class ProductionPlanningProduct(models.Model):
    _name = 'so.production.planning.product'
    _description = 'Production Planning Product Lines'

    so_planning_id = fields.Many2one('so.production.planning', string='Planning Reference', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(string='Quantity', required=True, default=1.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', required=True)

    def action_manufacturing_plan_wizard(self):
        self.ensure_one()
        spp_line = self.env['so.production.planning.line'].search(
            [
                ('planning_id', '=', self.so_planning_id.id),
                ('product_id', '=', self.product_id.id)
            ], order="id desc")
        date_from = self.so_planning_id.date
        remaining_qty = self.quantity
        if spp_line:
            date_from = spp_line[0].to_date + timedelta(days=1)
            sum_line_qty = sum(spp_line.mapped('target_quantity'))
            remaining_qty = max(self.quantity - sum_line_qty, 0.0)

        return {
            'type': 'ir.actions.act_window',
            'name': 'Manufacturing Plan Consumption',
            'res_model': 'so.production.planning.product.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_so_planning_id': self.so_planning_id.id,
                'default_so_planning_line_id': self.id,
                'default_product_id': self.product_id.id,
                'default_quantity': remaining_qty,
                'default_uom_id': self.uom_id.id,
                'default_date_from': date_from,
            }
        }


class SOProductionPlanningLine(models.Model):
    _name = 'so.production.planning.line'
    _description = 'Production Planning Line'

    sequence = fields.Integer(string='Sequence', default=10)

    from_date = fields.Date(string='From Date')
    to_date = fields.Date(string='To Date')
    planning_id = fields.Many2one(
        'so.production.planning',
        string='Plan Reference',
        ondelete='cascade'
    )
    mrp_id = fields.Many2one(
        'mrp.production',
        string='Manufacturing Order',
        ondelete='cascade'
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True
    )
    target_quantity = fields.Float(
        string='Target Qty',
        digits='Product Unit of Measure',
        required=True
    )
    initial_quantity = fields.Float(
        string='Initial Qty',
        digits='Product Unit of Measure'
    )
    remarks = fields.Text(string='Remarks')

    allowed_product_ids = fields.Many2many(
        'product.product',
        compute='_compute_allowed_products',
        string='Allowed Products'
    )

    @api.depends('planning_id')
    def _compute_allowed_products(self):
        for line in self:
            if line.planning_id:
                line.allowed_product_ids = line.planning_id.planned_product_ids.mapped('product_id')
            else:
                line.allowed_product_ids = False

    @api.onchange('target_quantity')
    def _onchnage_taget_quantity(self):
        for rec in self:
            if rec.target_quantity:
                difference = rec.initial_quantity - rec.target_quantity
                if difference > 0:
                    plan_id = rec.env['so.production.planning'].search([('display_name', '=', rec.planning_id.name)], limit=1)
                    new_line_vals = {
                        'product_id': rec.product_id.id,
                        'target_quantity': difference,
                        'initial_quantity': difference,
                        'from_date': rec.from_date,
                        'to_date': rec.to_date,
                        'remarks': rec.remarks,
                        'planning_id': plan_id.id,
                    }
                    new_record = rec.create(new_line_vals)
                    rec.initial_quantity = rec.initial_quantity - difference
                    # rec.planning_id.planning_line_ids = [(0, 0, new_line_vals)]

                elif not rec.initial_quantity:
                    rec.initial_quantity = rec.target_quantity
                else:
                    raise ValidationError(
                        "Target quantity cannot be less than or equal to initial quantity."
                    )
