from openpyxl.styles.builtins import total

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

from odoo.tools import date_utils
import io
import json
import base64
from datetime import date
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class BudgetManagement(models.Model):
    _name = 'budget.management'
    _description = 'Budget Management'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Budget Reference', required=True, copy=False, readonly=True,
                       default=lambda self: _('New'))
    budget_type = fields.Selection([
        ('project', 'Project Wise'),
        ('product', 'Product Wise'),
        # ('sale_order', 'Sales Order Wise')
    ], string='Budget Type', required=True, default='project')

    project_id = fields.Many2one('project.project', string='Project')
    sale_order_id = fields.Many2one('sale.order', string='Sales Order', domain="[('state', 'in', ['draft', 'sent','sale', 'done']),('project_id', '=', project_id)]")
    product_id = fields.Many2one('product.product', string='Product',     domain="[('id', 'in', allowed_product_ids)]")
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    date_from = fields.Date(string='Start Date', required=True)
    date_to = fields.Date(string='End Date', required=True)

    raw_material_line_ids = fields.One2many('budget.raw.material.line', 'budget_id', string='Raw Material Lines')
    finish_product_line_ids = fields.One2many('budget.finish.product.line', 'budget_id', string='Manufacturing Product Lines')
    other_product_line_ids = fields.One2many('budget.other.product.line', 'budget_id', string='Other Product Lines')
    other_cost_line_ids = fields.One2many('budget.other.cost.line', 'budget_id', string='Other Cost Lines')
    material_consumption_line_ids = fields.One2many('budget.material.consumption.line', 'budget_id', string='Material consumption Lines')
    other_cost_budgeted_line_ids = fields.One2many('other.cost.budgeted.line', 'budget_id', string='Other Cost Budgeted Lines')


    total_raw_material_cost = fields.Float(string='Total Raw Material Cost', compute='_compute_totals', store=True)
    total_finish_product_cost = fields.Float(string='Total Manufacturing Products Cost', compute='_compute_totals', store=True)
    total_other_product_cost = fields.Float(string='Total Other Products Cost', compute='_compute_totals', store=True)
    total_other_cost = fields.Float(string='Total Others Cost',compute='_compute_totals', store=True)
    total_material_consumption = fields.Float(string='Total Material Consumption',compute='_compute_totals', store=True)

    total_other_cost_consumption = fields.Float(string='Total Other Cost Consumption',compute='_compute_totals', store=True)



    total_budget = fields.Float(string='Total Budget', compute='_compute_totals', store=True)

    analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('Approval_pending', 'Approval Pending'),
        ('approved', 'Approved'),
        ('closed', 'Closed'),
        ('cancel', 'Cancelled')
    ], string='Status', default='draft', tracking=True)

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'budget'), ('company_id', '=', company_id)]",
                                        readonly=True, help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'budget'),
                                             ('company_id', '=', self.env.company.id)],
                                            order="sequence asc", limit=1)
                                        )

    is_approved = fields.Boolean(
        string="Is Approved",
        default=False
    )
    budget_history_line_ids = fields.One2many('budget.approval.history',
                                              'budget_management_id', string='Approval History',
                                              readonly=True
                                              )

    notes = fields.Text(string='Notes')

    merged_budget_ids = fields.One2many(
        'budget.management',
        'merged_from_budget_id',
        string="Merged Budgets"
    )

    merged_from_budget_id = fields.Many2one(
        'budget.management',
        string="Merged From Budget"
    )

    merged_budget_count = fields.Integer(
        string="Merged Budgets Count",
        compute='_compute_merged_budget_count'
    )

    def _compute_merged_budget_count(self):
        for record in self:
            record.merged_budget_count = len(record.merged_budget_ids)

    allowed_product_ids = fields.Many2many(
        'product.product',
        string='Allowed Products',
        compute='_compute_allowed_products',
        store=False
    )

    @api.depends('sale_order_id')
    def _compute_allowed_products(self):
        for record in self:
            if record.sale_order_id:
                # Get products from sale order lines
                record.allowed_product_ids = record.sale_order_id.order_line.mapped('product_id')
            else:
                record.allowed_product_ids = self.env['product.product'].search([('sale_ok', '=', True)])

    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.budget_type == 'project':
            return {
                'domain': {
                    'sale_order_id': [('project_id', '=', self.project_id.id)]
                }
            }
        return {}

    @api.depends('raw_material_line_ids.subtotal','finish_product_line_ids.subtotal', 'other_product_line_ids.subtotal', 'other_cost_line_ids.subtotal', 'material_consumption_line_ids.subtotal', 'material_consumption_line_ids.subtotal', 'other_cost_budgeted_line_ids.subtotal')
    def _compute_totals(self):
        for budget in self:
            budget.total_raw_material_cost = sum(line.subtotal for line in budget.raw_material_line_ids)
            budget.total_finish_product_cost = sum(line.unit_price * line.quantity for line in budget.finish_product_line_ids)
            budget.total_other_product_cost = sum(line.unit_price * line.quantity for line in budget.other_product_line_ids)
            budget.total_other_cost = sum(line.subtotal for line in budget.other_cost_line_ids)
            budget.total_other_cost_consumption = sum(line.subtotal for line in budget.other_cost_budgeted_line_ids)
            budget.total_material_consumption = sum(line.subtotal for line in budget.material_consumption_line_ids)

            budget.total_budget = budget.total_finish_product_cost + budget.total_other_product_cost + budget.total_other_cost


    @api.onchange('project_id')
    def _onchange_project_analytic_account(self):
        """Set the analytic account from the linked project when project is selected"""
        if self.project_id:
            self.analytic_account_id = self.project_id.account_id

    @api.onchange('sale_order_id')
    def _onchange_sale_order(self):
        if  self.budget_type == 'project' and self.sale_order_id:
            self.raw_material_line_ids = False
            self.finish_product_line_ids = False
            self.other_product_line_ids = False

            # Dictionary to aggregate raw materials by product
            raw_materials = {}
            finish_lines = []
            other_product_lines = []

            for order_line in self.sale_order_id.order_line:
                if order_line.product_id and order_line.product_id.bom_ids:
                    # Get BOM for the product
                    bom = self.env['mrp.bom'].search([
                        ('product_tmpl_id', '=', order_line.product_id.product_tmpl_id.id),
                        ('type', '=', 'normal')
                    ], limit=1)

                    if bom:
                        finish_product_cost = 0
                        # Calculate raw materials and track finish product cost
                        for bom_line in bom.bom_line_ids:
                            key = (bom_line.product_id.id, bom_line.product_uom_id.id)
                            component_cost = bom_line.product_qty * order_line.product_uom_qty * bom_line.product_id.standard_price
                            finish_product_cost += component_cost

                            if key in raw_materials:
                                raw_materials[key]['quantity'] += bom_line.product_qty * order_line.product_uom_qty
                                raw_materials[key]['component_cost'] += component_cost
                            else:
                                raw_materials[key] = {
                                    'product_id': bom_line.product_id.id,
                                    'item_origin': bom_line.product_id.item_origin,
                                    'uom_id': bom_line.product_uom_id.id,
                                    'quantity': bom_line.product_qty * order_line.product_uom_qty,
                                    'unit_price': bom_line.product_id.standard_price,
                                    'sale_price': bom_line.product_id.list_price,
                                    'component_cost': component_cost
                                }

                    # Add finish product line with calculated cost
                    finish_lines.append((0, 0, {
                        'product_id': order_line.product_id.id,
                        'quantity': order_line.product_uom_qty,
                        'uom_id': order_line.product_uom.id,
                        'unit_price': finish_product_cost / order_line.product_uom_qty if order_line.product_uom_qty else 0,
                        'sale_price': order_line.price_unit,
                        'margin_price': 0
                    }))
                else:
                    other_product_lines.append((0, 0, {
                        'product_id': order_line.product_id.id,
                        'quantity': order_line.product_uom_qty,
                        'uom_id': order_line.product_uom.id,
                        'unit_price': order_line.product_id.standard_price,
                        # 'sale_price': order_line.price_unit,
                        # 'margin_price': 0
                    }))

            # Create merged raw material lines
            raw_lines = [(0, 0, {
                'product_id': vals['product_id'],
                'item_origin': vals['item_origin'],
                'quantity': vals['quantity'],
                'uom_id': vals['uom_id'],
                'unit_price': vals['unit_price'],
                'sale_price': vals['sale_price']
            }) for vals in raw_materials.values()]

            self.raw_material_line_ids = raw_lines
            self.finish_product_line_ids = finish_lines
            self.other_product_line_ids = other_product_lines



    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Load BOM components when product is selected for product-wise budgets"""
        if self.budget_type == 'product' and self.product_id:
            self.raw_material_line_ids = False
            self.finish_product_line_ids = False

            # Get quantity from sale order line if available
            quantity = 1.0
            if self.sale_order_id:
                so_line = self.sale_order_id.order_line.filtered(
                    lambda l: l.product_id == self.product_id
                )
                if so_line:
                    quantity = so_line[0].product_uom_qty

            raw_materials = {}
            finish_product_cost = 0

            if self.product_id.bom_ids:
                # Get the BOM
                bom = self.env['mrp.bom'].search([
                    ('product_tmpl_id', '=', self.product_id.product_tmpl_id.id),
                    ('type', '=', 'normal')
                ], limit=1)

                if bom:
                    for bom_line in bom.bom_line_ids:
                        component_cost = bom_line.product_qty * bom_line.product_id.standard_price
                        finish_product_cost += component_cost

                        # Aggregate raw materials
                        key = (bom_line.product_id.id, bom_line.product_uom_id.id)
                        if key in raw_materials:
                            raw_materials[key]['quantity'] += bom_line.product_qty
                            raw_materials[key]['component_cost'] += component_cost
                        else:
                            raw_materials[key] = {
                                'product_id': bom_line.product_id.id,
                                'item_origin': bom_line.product_id.item_origin,
                                'uom_id': bom_line.product_uom_id.id,
                                'quantity': bom_line.product_qty,
                                'unit_price': bom_line.product_id.standard_price,
                                'sale_price': bom_line.product_id.list_price,
                                'component_cost': component_cost
                            }

            # Create merged raw material lines
            raw_lines = [(0, 0, {
                'product_id': vals['product_id'],
                'item_origin': vals['item_origin'],
                'quantity': vals['quantity'],
                'uom_id': vals['uom_id'],
                'unit_price': vals['unit_price'],
                'sale_price': vals['sale_price']
            }) for vals in raw_materials.values()]

            # Create finish product line with calculated cost
            self.raw_material_line_ids = raw_lines
            self.finish_product_line_ids = [(0, 0, {
                'product_id': self.product_id.id,
                'quantity': quantity,
                'uom_id': self.product_id.uom_id.id,
                'unit_price': finish_product_cost,
                'sale_price': finish_product_cost
            })]

    def action_update_prices(self):
        for budget in self:
            for line in budget.raw_material_line_ids.filtered(lambda l: not l.is_section and l.product_id):
                line.write({
                    'unit_price': line.product_id.standard_price,
                    'sale_price': line.product_id.list_price,
                })

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    # def action_approve(self):
    #     self.write({'state': 'approved'})

    def action_approve(self):
        for rec in self:
            rec.ensure_one()
            current_stage = rec.approval_stage_id
            next_stage = rec.env['approval.line'].search([
                ('config_id.approval_type', '=', 'budget'),
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)

            if next_stage and rec.env.user in current_stage.user_ids:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.approval_stage_id = next_stage.id
                rec.state = 'confirmed'
            elif next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")
            elif not next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            else:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.write({
                    'is_approved': True,
                    'state': 'approved'
                })

    def _create_history_data(self, action_type, from_stage, to_stage, notes='', is_send_back=False):
        self.env['budget.approval.history'].create({
            'action_type': action_type,
            'from_stage': from_stage.id if from_stage else False,
            'to_stage': to_stage.id if to_stage else False,
            'budget_management_id': self.id,
            'user_id': self.env.user.id,
            'date': fields.Datetime.now(),
            'send_back_note': notes,
            'is_send_back': is_send_back
        })

    #
    def action_send_back(self):
        return {
            'name': "Budget Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.budget.sent.back.wizard',
            'view_id': self.env.ref('pasha_budget_management.sent_back_money_wizard_form').id,
            'target': 'new',
        }

    def sent_approval_back(self, notes='', is_send_back=False):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'budget'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in current_stage.user_ids:
            self._create_history_data('sent_approval_back', current_stage, previous_stage, notes=notes,
                                      is_send_back=is_send_back)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'confirmed'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def action_close(self):
        self.write({'state': 'closed'})

    def action_cancel(self):
        self.write({'state': 'cancel', 'is_approved': False})


    def action_draft(self):
        for record in self:
            if record.state == "cancel":
                record.state = "draft"
                history_data = {
                    'action_type': 'reset',
                    'from_stage': record.approval_stage_id.id,
                    'to_stage': False,
                    'budget_management_id': record.id,
                    'user_id': record.env.user.id,
                    'date': fields.Datetime.now()
                }

                new_stage_id = record.env["approval.line"].search(
                    [("config_id.approval_type", "=", 'budget'), ("company_id", "=", record.company_id.id)],
                    order="sequence asc",
                    limit=1,
                )
                # record.stage_id = new_stage_id.id
                record.approval_stage_id = new_stage_id.id
                history_data['to_stage'] = new_stage_id.id
                record.env['budget.approval.history'].create(history_data)

            else:
                raise ValidationError(
                    _("Budget can only be set to draft from cancel stage")
                )


    @api.model_create_multi
    def create(self, vals_list):
        # Generate sequence numbers for all records that need one
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('budget.management') or _('New')
        return super().create(vals_list)

    def action_merge_budgets(self):
        if len(self) < 2:
            raise UserError(_("Please select at least 2 budgets to merge"))

        # Validate all budgets are product-wise and have sales orders
        if any(b.budget_type != 'product' for b in self):
            raise UserError(_("All budgets must be product-wise budgets"))
        if any(not b.sale_order_id for b in self):
            raise UserError(_("All budgets must be linked to sales orders"))

        # Create new merged budget
        new_budget = self.env['budget.management'].create({
            'name': self.env['ir.sequence'].next_by_code('budget.management'),
            'budget_type': 'project',
            'project_id': self[0].project_id.id,
            'sale_order_id': self[0].sale_order_id.id,
            'date_from': min(self.mapped('date_from')),
            'date_to': max(self.mapped('date_to')),
            'analytic_account_id': self[0].analytic_account_id.id,
            'company_id': self[0].company_id.id,
            'state': 'draft',
            'notes': "\n".join(b.notes for b in self if b.notes),
        })

        # Dictionaries to aggregate merged data
        raw_materials = {}
        finish_products = {}
        other_products = {}
        other_costs = {}

        for budget in self:
            # Merge raw material lines
            for line in budget.raw_material_line_ids:
                key = (line.product_id.id, line.uom_id.id, line.unit_price)
                if key in raw_materials:
                    raw_materials[key]['quantity'] += line.quantity
                else:
                    raw_materials[key] = {
                        'product_id': line.product_id.id,
                        'item_origin': line.product_id.item_origin,
                        'uom_id': line.uom_id.id,
                        'quantity': line.quantity,
                        'unit_price': line.unit_price,
                        'sale_price': line.sale_price,
                    }

            # Merge finish product lines
            for line in budget.finish_product_line_ids:
                key = line.product_id.id
                if key in finish_products:
                    finish_products[key]['quantity'] += line.quantity
                    finish_products[key]['unit_price'] = (
                            (finish_products[key]['unit_price'] * finish_products[key]['quantity'] +
                             line.unit_price * line.quantity) /
                            (finish_products[key]['quantity'] + line.quantity)
                    )
                    finish_products[key]['sale_price'] = line.sale_price
                    finish_products[key]['margin_price'] = line.margin_price
                    finish_products[key]['margin_percent'] = line.margin_percent
                    finish_products[key]['subtotal']= line.subtotal
                else:
                    finish_products[key] = {
                        'product_id': line.product_id.id,
                        'quantity': line.quantity,
                        'uom_id': line.uom_id.id,
                        'unit_price': line.unit_price,
                        'sale_price': line.sale_price,
                        'margin_price': line.margin_price,
                        'margin_percent': line.margin_percent,

                    }

            # Merge other product lines
            for line in budget.other_product_line_ids:
                key = line.product_id.id
                if key in other_products:
                    other_products[key]['quantity'] += line.quantity
                    other_products[key]['unit_price'] = (
                            (other_products[key]['unit_price'] * other_products[key]['quantity'] +
                             line.unit_price * line.quantity) /
                            (other_products[key]['quantity'] + line.quantity)
                    )
                    other_products[key]['sale_price'] = line.sale_price
                    other_products[key]['margin_price'] = line.margin_price
                    other_products[key]['margin_percent'] = line.margin_percent
                    other_products[key]['subtotal'] = line.subtotal
                else:
                    other_products[key] = {
                        'product_id': line.product_id.id,
                        'quantity': line.quantity,
                        'uom_id': line.uom_id.id,
                        'unit_price': line.unit_price,
                        'sale_price': line.sale_price,
                        'margin_price': line.margin_price,
                        'margin_percent': line.margin_percent,
                    }

            # Merge other cost lines
            for line in budget.other_cost_line_ids:
                key = (line.product_id.id, line.cost_type.id, line.account_id.id)
                if key in other_costs:
                    other_costs[key]['quantity'] += line.quantity
                    other_costs[key]['unit_price'] = (
                            (other_costs[key]['unit_price'] * other_costs[key]['quantity'] +
                             line.unit_price * line.quantity) /
                            (other_costs[key]['quantity'] + line.quantity)
                    )

                else:
                    other_costs[key] = {
                        'product_id': line.product_id.id,
                        'cost_type': line.cost_type.id,
                        'account_id': line.account_id.id,
                        'quantity': line.quantity,
                        'uom_id': line.uom_id.id,
                        'unit_price': line.unit_price,
                    }

        # Create merged lines in new budget
        new_budget.write({
            'raw_material_line_ids': [(0, 0, vals) for vals in raw_materials.values()],
            'finish_product_line_ids': [(0, 0, vals) for vals in finish_products.values()],
            'other_product_line_ids': [(0, 0, vals) for vals in other_products.values()],
            'other_cost_line_ids': [(0, 0, vals) for vals in other_costs.values()],
        })

        # Copy approval history
        for budget in self:
            for history in budget.budget_history_line_ids:
                history.copy({
                    'budget_management_id': new_budget.id,
                })

        # Set merge relationships
        new_budget.write({
            'merged_budget_ids': [(6, 0, self.ids)]
        })
        self.write({
            'merged_from_budget_id': new_budget.id
        })

        return {
            'name': _('Merged Budget'),
            'type': 'ir.actions.act_window',
            'res_model': 'budget.management',
            'res_id': new_budget.id,
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'form_view_initial_mode': 'edit',
                'show_merged_budgets': True
            },
        }

    def action_show_merged_budgets(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Merged Budgets'),
            'res_model': 'budget.management',
            'domain': [('id', 'in', self.merged_budget_ids.ids)],
            'view_mode': 'list,form',
            'target': 'current',
        }

    def print_budget_report(self):
        return self.env.ref('pasha_budget_management.action_report_budget').report_action(self)

    def action_update_sales_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            raise UserError(_("No Sales Order linked to this budget!"))

        if self.sale_order_id.state not in ['draft', 'sent']:
            raise UserError(_("You can only update sales orders in 'Quotation' or 'Quotation Sent' state!"))

        try:
            # Prepare line values for all products
            order_lines = []

            # Add manufacturing products
            for line in self.finish_product_line_ids:
                if not line.product_id:
                    continue
                order_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.quantity,
                    'price_unit': line.subtotal,
                    'product_uom': line.uom_id.id,
                }))

            # Add other products
            for line in self.other_product_line_ids:
                if not line.product_id:
                    continue
                order_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.quantity,
                    'price_unit': line.subtotal,
                    'product_uom': line.uom_id.id,
                }))
            # for line in self.other_cost_line_ids:
            #     if not line.product_id:
            #         continue
            #     order_lines.append((0, 0, {
            #         'product_id': line.product_id.id,
            #         'product_uom_qty': line.quantity,
            #         'price_unit': line.subtotal,
            #         'product_uom': line.uom_id.id,
            #     }))

            # First remove all existing lines
            self.sale_order_id.write({'order_line': [(5, 0, 0)]})

            # Then add the new lines
            self.sale_order_id.write({'order_line': order_lines})
            current_stage = self.sale_order_id.sales_stage_id
            sales_order_next_stage = self.env['sales.stage'].search([
                ('is_offering', '!=', True), ('is_costing', '!=', True), ('is_negotiation', '!=', True),
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)

            self.sale_order_id.sales_stage_id = sales_order_next_stage.id
            self.sale_order_id.is_approval_toggle = False

            # Show success notification
            message = _("Sales Order updated successfully with %d products") % len(order_lines)
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'message': message,
                    'type': 'success',
                    'sticky': False,
                    'next': {
                        'type': 'ir.actions.act_window',
                        'res_model': 'sale.order',
                        'res_id': self.sale_order_id.id,
                        'views': [(False, 'form')],
                        'target': 'current',
                    }
                }
            }

        except Exception as e:
            raise UserError(_("Error updating sales order: %s") % str(e))

    def action_create_budget(self):
        self.ensure_one()
        return {
            'name': _('Create Budget'),
            'type': 'ir.actions.act_window',
            'res_model': 'budget.creation.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_parent_budget_id': self.id,
                'default_project_id': self.project_id.id if self.project_id else False,
                'default_sale_order_id': self.sale_order_id.id,
                'default_budget_type': 'product',
            }
        }

    def _prepare_cost_sheet_data(self):
        """Prepare data for Cost Sheet (first sheet) with item origin grouping"""
        data = {
            'raw_materials': {
                'local': [],
                'foreign': []
            },
            'other_products': [],
            'other_costs': []
        }

        # Group raw materials by item_origin
        for line in self.raw_material_line_ids:
            item = {
                'item_name': line.product_id.name,
                'item_origin': line.item_origin or 'local',
                'specification': line.product_id.default_code or '-',
                'unit': line.uom_id.name,
                'unit_price': line.unit_price,
                'unit_required': line.quantity,
                'cost': line.subtotal,
            }
            data['raw_materials'][item['item_origin']].append(item)

        # Other products
        for line in self.other_product_line_ids:
            data['other_products'].append({
                'item_name': line.product_id.name,
                'specification': line.product_id.default_code or '-',
                'unit': line.uom_id.name,
                'unit_price': line.unit_price,
                'unit_required': line.quantity,
                'cost': line.subtotal,
            })

        # Other costs
        for line in self.other_cost_line_ids:
            data['other_costs'].append({
                'item_name': line.product_id.name if line.product_id else line.name,
                'specification': line.product_id.default_code if line.product_id else '-',
                'unit': line.uom_id.name if line.uom_id else '-',
                'unit_price': line.unit_price,
                'unit_required': line.quantity,
                'cost': line.subtotal,
            })

        return data

    def _prepare_cost_vs_actual_data(self):
        """Prepare data for Cost vs Actual sheet using MO Overview report logic"""
        data = {
            'raw_materials': {
                'local': [],
                'foreign': []
            },
            'other_products': [],
            'other_costs': [],
        }

        # Get all MOs for this project
        mos = self.env['mrp.production'].search([
            ('project_id', '=', self.project_id.id),
            ('product_id', '=', self.product_id.id)
        ])

        total_manufactured_qty = sum(mos.mapped(lambda mo: mo.qty_produced or 0.0))

        # Prepare raw materials using MO Overview report logic
        for line in self.raw_material_line_ids:
            total_actual_qty = 0
            total_actual_cost = 0

            for mo in mos:
                # Find matching raw moves for this product
                for move in mo.move_raw_ids.filtered(lambda m: m.product_id == line.product_id):
                    if move.state == 'done':
                        # Use the same cost calculation as MO Overview report
                        unit_cost = move.product_id.uom_id._compute_price(
                            move.product_id.standard_price,
                            move.product_uom
                        )
                        actual_qty = move.quantity
                        actual_cost = unit_cost * actual_qty

                        total_actual_qty += actual_qty
                        total_actual_cost += actual_cost

            # Calculate averages and variances
            actual_unit_price = total_actual_cost / total_actual_qty if total_actual_qty else 0

            if total_actual_qty:
                unit_price_var = line.unit_price - actual_unit_price
                qty_var = line.quantity - (total_actual_qty / total_manufactured_qty)
                cost_var = line.subtotal - (total_actual_cost / total_manufactured_qty)
            else:
                unit_price_var = '-'
                qty_var = '-'
                cost_var = '-'

            item_data = {
                'item_name': line.product_id.name,
                'specification': line.product_id.default_code or '-',
                'unit': line.uom_id.name,
                'budgeted_unit_price': line.unit_price,
                'budgeted_unit': line.quantity,
                'budgeted_cost': line.subtotal,
                'actual_unit_price': actual_unit_price,
                'actual_unit_consumed': total_actual_qty / total_manufactured_qty,
                'actual_cost': total_actual_cost / total_manufactured_qty,
                'unit_price_variance': unit_price_var,
                'unit_variance': qty_var,
                'cost_variance': cost_var,
            }

            # Group by item origin
            item_origin = line.item_origin or 'local'
            data['raw_materials'][item_origin].append(item_data)

        # Keep existing other products and costs logic
        for line in self.other_product_line_ids:
            data['other_products'].append({
                'item_name': line.product_id.name,
                'specification': line.product_id.default_code or '-',
                'unit': line.uom_id.name,
                'budgeted_unit_price': line.unit_price,
                'budgeted_unit': line.quantity,
                'budgeted_cost': line.subtotal,
                'actual_unit_price': '-',
                'actual_unit_consumed': '-',
                'actual_cost': '-',
                'unit_price_variance': '-',
                'unit_variance': '-',
                'cost_variance': '-',
            })

        # OTHER COSTS
        # Compute total finished quantity from sale order lines with BOM
        total_finished_qty = sum(
            line.product_uom_qty
            for line in self.sale_order_id.order_line
            if line.product_id.bom_ids
        ) if self.sale_order_id else 0.0
        if total_finished_qty == 0.0:
            total_finished_qty = 1.0  # avoid division by zero

        AnalyticLine = self.env['account.analytic.line']

        for line in self.other_cost_line_ids:
            domain = [
                ('account_id', '=', self.analytic_account_id.id),
                ('general_account_id', '=', line.account_id.id),
            ]
            # if self.date_from:
            #     domain.append(('date', '>=', self.date_from))
            # if self.date_to:
            #     domain.append(('date', '<=', self.date_to))

            analytic_lines = AnalyticLine.search(domain)
            actual_cost = -sum(analytic_lines.mapped('amount'))

            actual_unit_price = actual_cost / total_finished_qty if total_finished_qty else 0

            unit_price_var = line.unit_price - actual_unit_price
            qty_var = line.quantity - total_finished_qty
            cost_var = line.subtotal - actual_cost

            data['other_costs'].append({
                'item_name': line.product_id.name if line.product_id else (line.cost_type.name or '-'),
                'specification': line.product_id.default_code if line.product_id else '-',
                'unit': line.uom_id.name if line.uom_id else '-',
                'budgeted_unit_price': line.unit_price,
                'budgeted_unit': line.quantity,
                'budgeted_cost': line.subtotal,
                'actual_unit_price': '-',
                'actual_unit_consumed': '-',
                'actual_cost': actual_cost / total_finished_qty,
                'unit_price_variance': '-',
                'unit_variance': '-',
                'cost_variance': cost_var,
            })

        return data

    def _write_report_header(self, sheet, workbook, company_name, quotation_title):
        """Write common header for both sheets"""
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'align': 'center',
            'valign': 'vcenter'
        })
        subtitle_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'align': 'center',
            'valign': 'vcenter'
        })

        # Merge cells for header (adjust columns based on sheet)
        if sheet.name == 'Cost Sheet':
            sheet.merge_range('A1:F1', '', title_format)
            sheet.merge_range('A2:F2', company_name, title_format)
            sheet.merge_range('A3:F3', quotation_title, subtitle_format)
            sheet.merge_range('A4:F4', '', title_format)
            sheet.merge_range('A5:F5', '', title_format)
        else:  # Cost Vs Actual sheet
            sheet.merge_range('A1:L1', '', title_format)
            sheet.merge_range('A2:L2', company_name, title_format)
            sheet.merge_range('A3:L3', quotation_title, subtitle_format)
            sheet.merge_range('A4:L4', '', title_format)
            sheet.merge_range('A5:L5', '', title_format)

        return 5  # Return the row number after header

    def print_cost_vs_actual_excel_report(self):
        self.ensure_one()

        # Create output stream
        output = io.BytesIO()

        # Create workbook with two sheets
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        # Prepare data
        cost_sheet_data = self._prepare_cost_sheet_data()
        cost_vs_actual_data = self._prepare_cost_vs_actual_data()

        # Get header information
        company_name = self.company_id.name or 'Company Name'
        quotation_title = self.sale_order_id.quotation_title if self.sale_order_id else 'Budget Report'

        # ========== COST SHEET ==========
        sheet1 = workbook.add_worksheet('Cost Sheet')

        # Define formats with borders
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D3D3D3',
            'border': 1
        })
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        total_format = workbook.add_format({
            'bold': True,
            'top': 1,
            'num_format': '#,##0.00',
            'border': 1
        })
        regular_format = workbook.add_format({'border': 1})  # For regular cells with border

        # Set column widths for Cost Sheet
        sheet1.set_column('A:A', 30)  # Item Name
        sheet1.set_column('B:B', 20)  # Specification
        sheet1.set_column('C:C', 10)  # Unit
        sheet1.set_column('D:D', 15)  # Unit Price
        sheet1.set_column('E:E', 15)  # Unit Required
        sheet1.set_column('F:F', 15)  # Cost

        # Write header for Cost Sheet
        row = self._write_report_header(sheet1, workbook, company_name, quotation_title)

        # Write headers for Cost Sheet
        headers = ['Item Name', 'Specification', 'Unit', 'Unit Price', 'Unit Required', 'Cost']
        for col, header in enumerate(headers):
            sheet1.write(row, col, header, header_format)
        row += 1

        # Write raw materials data grouped by item origin
        sheet1.write(row, 0, 'RAW MATERIALS', bold_format)
        for col in range(1, len(headers)):
            sheet1.write(row, col, '', regular_format)
        row += 1

        raw_total = 0.0

        # Group by item origin: local and foreign
        for origin in ['local', 'foreign']:
            items = cost_sheet_data['raw_materials'].get(origin, [])
            if not items:
                continue

            origin_title = 'LOCAL MATERIALS' if origin == 'local' else 'FOREIGN MATERIALS'

            # Write origin group header
            sheet1.write(row, 0, origin_title, bold_format)
            for col in range(1, len(headers)):
                sheet1.write(row, col, '', regular_format)
            row += 1

            group_total = 0.0

            # Write each item in the group
            for item in items:
                sheet1.write(row, 0, item['item_name'], regular_format)
                sheet1.write(row, 1, item['specification'], regular_format)
                sheet1.write(row, 2, item['unit'], regular_format)
                sheet1.write_number(row, 3, item['unit_price'], currency_format)
                sheet1.write_number(row, 4, item['unit_required'], currency_format)
                sheet1.write_number(row, 5, item['cost'], currency_format)
                group_total += item['cost']
                row += 1

            # Write subtotal for the group
            sheet1.write(row, 4, 'Subtotal:', bold_format)
            sheet1.write_number(row, 5, group_total, total_format)
            for col in range(0, 4):
                sheet1.write(row, col, '', regular_format)
            row += 2

            raw_total += group_total

        # Write overall raw material total
        sheet1.write(row, 4, 'Total (Raw Materials):', bold_format)
        sheet1.write_number(row, 5, raw_total, total_format)
        for col in range(0, 4):
            sheet1.write(row, col, '', regular_format)
        row += 2

        # Write other products data with borders
        sheet1.write(row, 0, 'OTHER PRODUCTS', bold_format)
        for col in range(1, len(headers)):  # Fill remaining cells with bordered empty cells
            sheet1.write(row, col, '', regular_format)
        row += 1

        for item in cost_sheet_data['other_products']:
            sheet1.write(row, 0, item['item_name'], regular_format)
            sheet1.write(row, 1, item['specification'], regular_format)
            sheet1.write(row, 2, item['unit'], regular_format)
            sheet1.write_number(row, 3, item['unit_price'], currency_format)
            sheet1.write_number(row, 4, item['unit_required'], currency_format)
            sheet1.write_number(row, 5, item['cost'], currency_format)
            row += 1

        # Write other products total with borders
        other_prod_total = sum(item['cost'] for item in cost_sheet_data['other_products'])
        sheet1.write(row, 4, 'Total:', bold_format)
        sheet1.write_number(row, 5, other_prod_total, total_format)
        for col in range(0, 4):  # Fill remaining cells with bordered empty cells
            sheet1.write(row, col, '', regular_format)
        row += 2

        # Write other costs data with borders
        sheet1.write(row, 0, 'OTHER COSTS', bold_format)
        for col in range(1, len(headers)):  # Fill remaining cells with bordered empty cells
            sheet1.write(row, col, '', regular_format)
        row += 1

        for item in cost_sheet_data['other_costs']:
            sheet1.write(row, 0, item['item_name'], regular_format)
            sheet1.write(row, 1, item['specification'], regular_format)
            sheet1.write(row, 2, item['unit'], regular_format)
            sheet1.write_number(row, 3, item['unit_price'], currency_format)
            sheet1.write_number(row, 4, item['unit_required'], currency_format)
            sheet1.write_number(row, 5, item['cost'], currency_format)
            row += 1

        # Write other costs total with borders
        other_cost_total = sum(item['cost'] for item in cost_sheet_data['other_costs'])
        sheet1.write(row, 4, 'Total:', bold_format)
        sheet1.write_number(row, 5, other_cost_total, total_format)
        for col in range(0, 4):  # Fill remaining cells with bordered empty cells
            sheet1.write(row, col, '', regular_format)
        row += 1

        # Write grand total with borders
        grand_total = raw_total + other_prod_total + other_cost_total
        sheet1.write(row, 4, 'GRAND TOTAL:', bold_format)
        sheet1.write_number(row, 5, grand_total, total_format)
        for col in range(0, 4):  # Fill remaining cells with bordered empty cells
            sheet1.write(row, col, '', regular_format)

        # ========== COST VS ACTUAL SHEET ==========
        sheet2 = workbook.add_worksheet('Cost Vs Actual')

        # Set column widths for Cost Vs Actual sheet
        sheet2.set_column('A:A', 30)  # Item Name
        sheet2.set_column('B:B', 20)  # Specification
        sheet2.set_column('C:C', 10)  # Unit
        sheet2.set_column('D:D', 15)  # Budgeted Unit Price
        sheet2.set_column('E:E', 15)  # Budgeted Unit
        sheet2.set_column('F:F', 15)  # Budgeted Cost
        sheet2.set_column('G:G', 15)  # Actual Unit Price
        sheet2.set_column('H:H', 15)  # Actual Unit Consumed
        sheet2.set_column('I:I', 15)  # Actual Cost
        sheet2.set_column('J:J', 15)  # Unit Price Variance
        sheet2.set_column('K:K', 15)  # Unit Variance
        sheet2.set_column('L:L', 15)  # Cost Variance

        # Write header for Cost Vs Actual sheet
        row = self._write_report_header(sheet2, workbook, company_name, quotation_title)

        # Write headers for Cost Vs Actual sheet
        headers = [
            'Item Name', 'Specification', 'Unit',
            'Budgeted Unit Price', 'Budgeted Unit', 'Budgeted Cost',
            'Actual Unit Price', 'Actual Unit Consumed', 'Actual Cost',
            'Unit Price Variance', 'Unit Variance', 'Cost Variance'
        ]
        for col, header in enumerate(headers):
            sheet2.write(row, col, header, header_format)
        row += 1

        # In the Cost Vs Actual sheet writing part:

        # 1. Write raw materials data with borders grouped by origin
        sheet2.write(row, 0, 'RAW MATERIALS', bold_format)
        for col in range(1, len(headers)):  # Fill remaining cells with bordered empty cells
            sheet2.write(row, col, '', regular_format)
        row += 1

        raw_total = 0.0
        actual_raw_total = 0.0  # This will accumulate actual costs for raw materials

        # Group by item origin: local and foreign
        for origin in ['local', 'foreign']:
            items = cost_vs_actual_data['raw_materials'].get(origin, [])
            if not items:
                continue

            origin_title = 'LOCAL MATERIALS' if origin == 'local' else 'FOREIGN MATERIALS'

            # Write origin group header
            sheet2.write(row, 0, origin_title, bold_format)
            for col in range(1, len(headers)):
                sheet2.write(row, col, '', regular_format)
            row += 1

            group_total = 0.0
            actual_group_total = 0.0

            # Write each item in the group
            for item in items:
                sheet2.write(row, 0, item['item_name'], regular_format)
                sheet2.write(row, 1, item['specification'], regular_format)
                sheet2.write(row, 2, item['unit'], regular_format)
                sheet2.write_number(row, 3, item['budgeted_unit_price'], currency_format)
                sheet2.write_number(row, 4, item['budgeted_unit'], currency_format)
                sheet2.write_number(row, 5, item['budgeted_cost'], currency_format)

                if isinstance(item['actual_unit_price'], (int, float)):
                    sheet2.write_number(row, 6, item['actual_unit_price'], currency_format)
                else:
                    sheet2.write(row, 6, item['actual_unit_price'], regular_format)

                if isinstance(item['actual_unit_consumed'], (int, float)):
                    sheet2.write_number(row, 7, item['actual_unit_consumed'], currency_format)
                else:
                    sheet2.write(row, 7, item['actual_unit_consumed'], regular_format)

                if isinstance(item['actual_cost'], (int, float)):
                    sheet2.write_number(row, 8, item['actual_cost'], currency_format)
                    actual_group_total += item['actual_cost']
                    actual_raw_total += item['actual_cost']  # Accumulate for total
                else:
                    sheet2.write(row, 8, item['actual_cost'], regular_format)

                sheet2.write(row, 9, item['unit_price_variance'], regular_format)
                sheet2.write(row, 10, item['unit_variance'], regular_format)
                sheet2.write(row, 11, item['cost_variance'], regular_format)

                group_total += item['budgeted_cost']
                row += 1

            # Write subtotal for the group
            sheet2.write(row, 4, 'Subtotal:', bold_format)
            sheet2.write_number(row, 5, group_total, total_format)
            if actual_group_total:
                sheet2.write_number(row, 8, actual_group_total, total_format)
            # Fill remaining cells with bordered empty cells
            for col in [0, 1, 2, 3, 6, 7, 9, 10, 11]:
                sheet2.write(row, col, '', regular_format)
            row += 1

            raw_total += group_total

        # Write overall raw material total
        sheet2.write(row, 4, 'Total (Raw Materials):', bold_format)
        sheet2.write_number(row, 5, raw_total, total_format)
        if actual_raw_total:
            sheet2.write_number(row, 8, actual_raw_total, total_format)
        # Fill remaining cells with bordered empty cells
        for col in [0, 1, 2, 3, 6, 7, 9, 10, 11]:
            sheet2.write(row, col, '', regular_format)
        row += 2

        # Then later in the grand total section:
        # Calculate actual_total properly by including other actual costs
        actual_other_costs = sum(
            item['actual_cost'] for item in cost_vs_actual_data['other_costs']
            if isinstance(item['actual_cost'], (int, float))
        )
        actual_total = actual_raw_total + actual_other_costs

        # Write grand total with borders (now includes operational costs)
        sheet2.write(row, 4, 'GRAND TOTAL:', bold_format)
        sheet2.write_number(row, 5, grand_total, total_format)
        sheet2.write_number(row, 8, actual_total, total_format)  # Use the calculated actual_total
        # Fill remaining cells with bordered empty cells
        for col in [0, 1, 2, 3, 6, 7, 9, 10, 11]:
            sheet2.write(row, col, '', regular_format)

        # 3. Write other products data with borders
        sheet2.write(row, 0, 'OTHER PRODUCTS', bold_format)
        for col in range(1, len(headers)):  # Fill remaining cells with bordered empty cells
            sheet2.write(row, col, '', regular_format)
        row += 1

        for item in cost_vs_actual_data['other_products']:
            sheet2.write(row, 0, item['item_name'], regular_format)
            sheet2.write(row, 1, item['specification'], regular_format)
            sheet2.write(row, 2, item['unit'], regular_format)
            sheet2.write_number(row, 3, item['budgeted_unit_price'], currency_format)
            sheet2.write_number(row, 4, item['budgeted_unit'], currency_format)
            sheet2.write_number(row, 5, item['budgeted_cost'], currency_format)
            sheet2.write(row, 6, item['actual_unit_price'], regular_format)
            sheet2.write(row, 7, item['actual_unit_consumed'], regular_format)
            sheet2.write(row, 8, item['actual_cost'], regular_format)
            sheet2.write(row, 9, item['unit_price_variance'], regular_format)
            sheet2.write(row, 10, item['unit_variance'], regular_format)
            sheet2.write(row, 11, item['cost_variance'], regular_format)
            row += 1

        # Write other products total with borders
        sheet2.write(row, 4, 'Total:', bold_format)
        sheet2.write_number(row, 5, other_prod_total, total_format)
        # Fill remaining cells with bordered empty cells
        for col in [0, 1, 2, 3, 6, 7, 8, 9, 10, 11]:
            sheet2.write(row, col, '', regular_format)
        row += 2

        # 4. Write other costs data with borders
        sheet2.write(row, 0, 'OTHER COSTS', bold_format)
        for col in range(1, len(headers)):  # Fill remaining cells with bordered empty cells
            sheet2.write(row, col, '', regular_format)
        row += 1

        for item in cost_vs_actual_data['other_costs']:
            sheet2.write(row, 0, item['item_name'], regular_format)
            sheet2.write(row, 1, item['specification'], regular_format)
            sheet2.write(row, 2, item['unit'], regular_format)
            sheet2.write_number(row, 3, item['budgeted_unit_price'], currency_format)
            sheet2.write_number(row, 4, item['budgeted_unit'], currency_format)
            sheet2.write_number(row, 5, item['budgeted_cost'], currency_format)
            sheet2.write(row, 6, item['actual_unit_price'], regular_format)
            sheet2.write(row, 7, item['actual_unit_consumed'], regular_format)
            sheet2.write(row, 8, item['actual_cost'], regular_format)
            sheet2.write(row, 9, item['unit_price_variance'], regular_format)
            sheet2.write(row, 10, item['unit_variance'], regular_format)
            sheet2.write(row, 11, item['cost_variance'], regular_format)
            row += 1

        # Write other costs total with borders
        sheet2.write(row, 4, 'Total:', bold_format)
        sheet2.write_number(row, 5, other_cost_total, total_format)
        # Fill remaining cells with bordered empty cells
        for col in [0, 1, 2, 3, 6, 7, 8, 9, 10, 11]:
            sheet2.write(row, col, '', regular_format)
        row += 1

        # Write grand total with borders (now includes operational costs)
        sheet2.write(row, 4, 'GRAND TOTAL:', bold_format)
        sheet2.write_number(row, 5, grand_total, total_format)
        sheet2.write_number(row, 8, actual_total, total_format)
        # Fill remaining cells with bordered empty cells
        for col in [0, 1, 2, 3, 6, 7, 9, 10, 11]:
            sheet2.write(row, col, '', regular_format)

        workbook.close()
        output.seek(0)

        # Create attachment
        report_name = f"Costing_vs_Actual_Report_{self.name.replace('/', '_')}"
        attachment = self.env['ir.attachment'].create({
            'name': f"{report_name}.xlsx",
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': 'budget.management',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        # Return download action
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def print_costing_excel_report(self):
        self.ensure_one()

        # Create output stream
        output = io.BytesIO()

        # Create workbook with two sheets
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        # Prepare data
        cost_sheet_data = self._prepare_cost_sheet_data()
        # cost_vs_actual_data = self._prepare_cost_vs_actual_data()

        # Get header information
        company_name = self.company_id.name or 'Company Name'
        quotation_title = self.sale_order_id.quotation_title if self.sale_order_id else 'Budget Report'

        # ========== COST SHEET ==========
        sheet1 = workbook.add_worksheet('Cost Sheet')

        # Define formats
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D3D3D3',
            'border': 1
        })
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        total_format = workbook.add_format({
            'bold': True,
            'top': 1,
            'num_format': '#,##0.00',
            'border': 1
        })
        regular_format = workbook.add_format({'border': 1})  # New format for regular cells with border

        # Set column widths
        sheet1.set_column('A:A', 30)  # Item Name
        sheet1.set_column('B:B', 20)  # Specification
        sheet1.set_column('C:C', 10)  # Unit
        sheet1.set_column('D:D', 15)  # Unit Price
        sheet1.set_column('E:E', 15)  # Unit Required
        sheet1.set_column('F:F', 15)  # Cost

        # Write header
        row = self._write_report_header(sheet1, workbook, company_name, quotation_title)

        # Write headers
        headers = ['Item Name', 'Specification', 'Unit', 'Unit Price', 'Unit Required', 'Cost']
        for col, header in enumerate(headers):
            sheet1.write(row, col, header, header_format)
        row += 1

        # Write raw materials data grouped by item origin
        sheet1.write(row, 0, 'RAW MATERIALS', bold_format)
        for col in range(1, len(headers)):
            sheet1.write(row, col, '', regular_format)
        row += 1

        raw_total = 0.0

        # Order of item origins
        for origin in ['local', 'foreign']:
            origin_label = 'LOCAL MATERIALS' if origin == 'local' else 'FOREIGN MATERIALS'
            origin_items = cost_sheet_data['raw_materials'].get(origin, [])

            if origin_items:
                # Group label
                sheet1.write(row, 0, origin_label, bold_format)
                for col in range(1, len(headers)):
                    sheet1.write(row, col, '', regular_format)
                row += 1

                group_total = 0.0

                # Group items
                for item in origin_items:
                    sheet1.write(row, 0, item['item_name'], regular_format)
                    sheet1.write(row, 1, item['specification'], regular_format)
                    sheet1.write(row, 2, item['unit'], regular_format)
                    sheet1.write_number(row, 3, item['unit_price'], currency_format)
                    sheet1.write_number(row, 4, item['unit_required'], currency_format)
                    sheet1.write_number(row, 5, item['cost'], currency_format)
                    group_total += item['cost']
                    row += 1

                # Group subtotal row
                sheet1.write(row, 4, 'Subtotal:', bold_format)
                sheet1.write_number(row, 5, group_total, total_format)
                for col in range(0, 4):
                    sheet1.write(row, col, '', regular_format)
                row += 2

                raw_total += group_total

        # Raw materials grand total
        sheet1.write(row, 4, 'Total (Raw Materials):', bold_format)
        sheet1.write_number(row, 5, raw_total, total_format)
        for col in range(0, 4):
            sheet1.write(row, col, '', regular_format)
        row += 2

        # Write other products data
        sheet1.write(row, 0, 'OTHER PRODUCTS', bold_format)
        # Fill remaining cells in the row with bordered empty cells
        for col in range(1, len(headers)):
            sheet1.write(row, col, '', regular_format)
        row += 1

        for item in cost_sheet_data['other_products']:
            sheet1.write(row, 0, item['item_name'], regular_format)
            sheet1.write(row, 1, item['specification'], regular_format)
            sheet1.write(row, 2, item['unit'], regular_format)
            sheet1.write_number(row, 3, item['unit_price'], currency_format)
            sheet1.write_number(row, 4, item['unit_required'], currency_format)
            sheet1.write_number(row, 5, item['cost'], currency_format)
            row += 1

        # Write other products total
        other_prod_total = sum(item['cost'] for item in cost_sheet_data['other_products'])
        sheet1.write(row, 4, 'Total:', bold_format)
        sheet1.write_number(row, 5, other_prod_total, total_format)
        # Fill remaining cells in the total row with bordered empty cells
        for col in range(0, 4):
            sheet1.write(row, col, '', regular_format)
        row += 2

        # Write other costs data
        sheet1.write(row, 0, 'OTHER COSTS', bold_format)
        # Fill remaining cells in the row with bordered empty cells
        for col in range(1, len(headers)):
            sheet1.write(row, col, '', regular_format)
        row += 1

        for item in cost_sheet_data['other_costs']:
            sheet1.write(row, 0, item['item_name'], regular_format)
            sheet1.write(row, 1, item['specification'], regular_format)
            sheet1.write(row, 2, item['unit'], regular_format)
            sheet1.write_number(row, 3, item['unit_price'], currency_format)
            sheet1.write_number(row, 4, item['unit_required'], currency_format)
            sheet1.write_number(row, 5, item['cost'], currency_format)
            row += 1

        # Write other costs total
        other_cost_total = sum(item['cost'] for item in cost_sheet_data['other_costs'])
        sheet1.write(row, 4, 'Total:', bold_format)
        sheet1.write_number(row, 5, other_cost_total, total_format)
        # Fill remaining cells in the total row with bordered empty cells
        for col in range(0, 4):
            sheet1.write(row, col, '', regular_format)
        row += 1

        # Write grand total
        grand_total = raw_total + other_prod_total + other_cost_total
        sheet1.write(row, 4, 'GRAND TOTAL:', bold_format)
        sheet1.write_number(row, 5, grand_total, total_format)
        # Fill remaining cells in the grand total row with bordered empty cells
        for col in range(0, 4):
            sheet1.write(row, col, '', regular_format)

        workbook.close()
        output.seek(0)

        # Create attachment
        report_name = f"Costing_Report_{self.name.replace('/', '_')}"
        attachment = self.env['ir.attachment'].create({
            'name': f"{report_name}.xlsx",
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': 'budget.management',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        # Return download action
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }


class BudgetRawMaterialLine(models.Model):
    _name = 'budget.raw.material.line'
    _description = 'Budget Raw Material Line'

    budget_id = fields.Many2one('budget.management', string='Budget', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product')
    item_origin = fields.Selection(
        [('local', 'Local'), ('foreign', 'Foreign')],
        string='Item Origin',
        default='local',
        help='Indicates whether this product is Local or Foreign'
    )
    quantity = fields.Float(string='Quantity', default=1.0, compute='_compute_quantity', store=True, recursive=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price')
    sale_price = fields.Float(string='Sales Price')
    subtotal = fields.Float(string='Subtotal', compute='_compute_subtotal', store=True)

    # Section handling fields
    is_section = fields.Boolean(string='Is Section', default=False)
    finished_product_id = fields.Many2one('product.product', string='Finished Product')
    sale_order_line_id = fields.Many2one('sale.order.line', string='Sale Order Line')

    created_budgeted_line_ids = fields.One2many(
        'budget.material.consumption.line',
        'original_budget_raw_material_line_id',
        string='Created Planned Lines'
    )

    @api.depends('budget_id.merged_budget_ids.raw_material_line_ids.product_id','budget_id.merged_budget_ids.raw_material_line_ids.quantity', 'budget_id.merged_budget_ids.raw_material_line_ids.unit_price')
    def _compute_quantity(self):
        for line in self:
            if not isinstance(line.budget_id.id, models.NewId):
                if line.budget_id.merged_budget_ids:
                    sum_qty = 0
                    line_price = 0
                    count = 0

                    for child_budget in line.budget_id.merged_budget_ids:
                        child_line = child_budget.raw_material_line_ids.filtered(
                            lambda l: l.product_id == line.product_id
                        )
                        total_cost_finished_qty = sum(child_budget.finish_product_line_ids.mapped('quantity'))

                        if child_line:
                            sum_qty += (child_line.quantity*total_cost_finished_qty)
                            line_price += child_line.unit_price
                            count += 1


                        # total_price = 0
                        # for mfg in child_budget.finish_product_line_ids:
                        #     for raw in child_budget.raw_material_line_ids:
                        #         total_price += raw.subtotal
                        #     mfg.write({
                        #         'unit_price': total_price,
                        #         'sale_price': total_price+((total_price * mfg.margin_percent) / 100),
                        #         'margin_price': ((total_price * mfg.margin_percent) / 100)
                        #     })
                        total_finish_price = 0

                        # for finish in child_budget.merged_from_budget_id.finish_product_line_ids:
                        #     if finish.product_id == child_budget.product_id:
                        #         is_finish_in = True
                        #         for raw in child_budget.raw_material_line_ids:
                        #             total_finish_price += raw.subtotal
                        #         finish.write({'unit_price': total_finish_price, 'sale_price': total_finish_price + (
                        #                     (total_finish_price * finish.margin_percent) / 100),
                        #                       'margin_price': (total_finish_price * finish.margin_percent) / 100})
                        #         total_finish_price = 0
                    #
                    # finish_qty = sum(finish.quantity for finish in child_budget.merged_from_budget_id.finish_product_line_ids)
                    # #
                    line.quantity = sum_qty
                    if count != 0:
                        line.unit_price = line_price/count

    def unlink(self):
        for line in self:
            product_info ={
                'id': line.product_id,
                'qty': line.quantity
            }
            parent=line.budget_id.merged_from_budget_id


            for raw_line in parent.raw_material_line_ids:
                if raw_line.product_id == product_info['id']:
                    current_qty = raw_line.quantity - product_info['qty']
                    if current_qty == 0:
                        raw_line.unlink()
                    else:
                        raw_line.quantity = current_qty

        result = super().unlink()
        return result

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        # Prepare all parent updates in a single operation
        parent_updates = []
        for record, vals in zip(records, vals_list):
            parent = record.budget_id.merged_from_budget_id
            if not parent:
                continue

            existing_product_ids = parent.raw_material_line_ids.mapped('product_id').ids
            if vals['product_id'] not in existing_product_ids:
                parent_updates.append({
                    'product_id': vals['product_id'],
                    'quantity': vals['quantity'],
                    'unit_price': vals['unit_price'],
                    'uom_id': vals['uom_id'],
                    'budget_id': parent.id
                })

        # Create all missing lines in one operation
        if parent_updates:
            self.env['budget.raw.material.line'].create(parent_updates)

        return records

    @api.depends('quantity', 'unit_price', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            if line.is_section:
                line.subtotal = 0
            else:
                line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.item_origin = self.product_id.item_origin


    def action_open_plan_consumption_wizard(self):
        self.ensure_one()

        total_planned_qty = sum(
            self.created_budgeted_line_ids.mapped('quantity')
        )
        planned_quantity = self.quantity - total_planned_qty
        return {
            'name': 'Plan Raw Material Consumption',
            'type': 'ir.actions.act_window',
            'res_model': 'plan.raw.material.consumption.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_budget_line_id': self.id,
                'default_product_id': self.product_id.id,
                'default_uom_id': self.uom_id.id,
                'default_unit_price': self.unit_price,
                'default_quantity': planned_quantity,
                'default_budget_id': self.budget_id.id,
                'default_item_origin': self.item_origin
            }
        }

class BudgetFinishProductLine(models.Model):
    _name = 'budget.finish.product.line'
    _description = 'Budget Finish Product Line'

    budget_id = fields.Many2one('budget.management', string='Budget', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity', default=1.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price', digits='Product Price', compute='_compute_cost_price', store=True)

    # Fields for user input
    margin_price = fields.Float(
        string='Margin (Amount)',
        digits='Product Price',
        help="Enter margin as fixed amount",
    )
    margin_percent = fields.Float(
        string='Margin (%)',
        digits='Discount',
        help="Enter margin as percentage",
    )
    # Computed fields
    sale_price = fields.Float(
        string='Sales Price',
        digits='Product Price',
        compute='_compute_prices',
        store=True
    )
    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_prices',
        store=True,
        digits='Product Price'
    )

    @api.depends(
        'budget_id.raw_material_line_ids.subtotal',
        'budget_id.other_product_line_ids.subtotal',
        'budget_id.other_cost_line_ids.subtotal'
    )
    def _compute_cost_price(self):
        for line in self:
            if line.budget_id.budget_type == 'product':
                budget = line.budget_id

                total_cost = sum(budget.raw_material_line_ids.mapped('subtotal')) + \
                             sum(budget.other_product_line_ids.mapped('subtotal')) + \
                             sum(budget.other_cost_line_ids.mapped('subtotal'))

                line.unit_price = total_cost

                for finish_parent in budget.merged_from_budget_id.finish_product_line_ids:
                    if finish_parent.product_id.id == budget.product_id.id:
                        finish_parent.unit_price = total_cost

    @api.depends('unit_price', 'margin_price', 'margin_percent', 'quantity')
    def _compute_prices(self):
        """Simplified price calculation in single method"""
        for line in self:
            # Calculate sale price based on which margin field was changed last
            if line.margin_price:
                line.sale_price = line.unit_price + line.margin_price
                line.margin_percent = (line.margin_price / line.unit_price * 100) if line.unit_price else 0
            elif line.margin_percent:
                margin_amount = (line.unit_price * line.margin_percent) / 100
                line.sale_price = line.unit_price + margin_amount
                line.margin_price = margin_amount
            else:
                line.sale_price = line.unit_price
                line.margin_price = 0
                line.margin_percent = 0

            # Calculate subtotal
            line.subtotal = line.quantity * line.sale_price

    @api.onchange('margin_price')
    def _onchange_margin_price(self):
        """Clear percent when value is entered"""
        if self.margin_price:
            self.margin_percent = 0

    @api.onchange('margin_percent')
    def _onchange_margin_percent(self):
        """Clear value when percent is entered"""
        if self.margin_percent:
            self.margin_price = 0

    @api.constrains('margin_percent')
    def _check_margin_percent(self):
        for line in self:
            if line.margin_percent < -100:
                raise ValidationError(_("Margin percentage cannot be less than -100%"))

    @api.constrains('margin_price')
    def _check_margin_price(self):
        for line in self:
            if line.margin_price < -line.unit_price:
                raise ValidationError(_("Margin amount cannot make sales price negative"))


class BudgetOtherProductLine(models.Model):
    _name = 'budget.other.product.line'
    _description = 'Budget Other Product Line'

    budget_id = fields.Many2one('budget.management', string='Budget', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity', default=1.0, compute='_compute_quantity', store=True, recursive=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price', digits='Product Price')

    # Fields for user input
    margin_price = fields.Float(
        string='Margin (Amount)',
        digits='Product Price',
        help="Enter margin as fixed amount",
    )
    margin_percent = fields.Float(
        string='Margin (%)',
        digits='Discount',
        help="Enter margin as percentage",
    )
    # Computed fields
    sale_price = fields.Float(
        string='Sales Price',
        digits='Product Price',
        compute='_compute_prices',
        store=True
    )
    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_prices',
        store=True,
        digits='Product Price'
    )

    @api.onchange('product_id')
    def _onchange_product(self):
        for rec in self:
            rec.unit_price = rec.product_id.standard_price

    def unlink(self):
        for line in self:
            product_info = {
                'id': line.product_id,
                'qty': line.quantity
            }
            parent = line.budget_id.merged_from_budget_id

            if parent:
                for other_line in parent.other_product_line_ids:
                    if other_line.product_id == product_info['id']:
                        current_qty = other_line.quantity - product_info['qty']
                        if current_qty == 0:
                            other_line.unlink()
                        else:
                            other_line.quantity = current_qty

        return super().unlink()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        # Prepare all parent updates in a single operation
        parent_updates = []
        for record, vals in zip(records, vals_list):
            parent = record.budget_id.merged_from_budget_id
            if not parent:
                continue

            existing_product_ids = parent.other_product_line_ids.mapped('product_id').ids
            if vals.get('product_id') not in existing_product_ids:
                parent_updates.append({
                    'product_id': vals['product_id'],
                    'quantity': vals.get('quantity', 1.0),
                    'uom_id': vals.get('uom_id'),
                    'unit_price': vals.get('unit_price', 0),
                    'sale_price': vals.get('sale_price', 0),
                    'budget_id': parent.id
                })

        # Create all missing lines in one operation
        if parent_updates:
            self.env['budget.other.product.line'].create(parent_updates)

        return records

    @api.depends('budget_id.merged_budget_ids.other_product_line_ids.product_id',
                 'budget_id.merged_budget_ids.other_product_line_ids.quantity',
                 'budget_id.merged_budget_ids.other_product_line_ids.unit_price')
    def _compute_quantity(self):
        for line in self:
            if line.budget_id.merged_budget_ids:
                sum_qty = 0
                sum_price = 0
                count = 0
                sum_margin_price = 0

                for child_budget in line.budget_id.merged_budget_ids:
                    child_line = child_budget.other_product_line_ids.filtered(
                        lambda l: l.product_id == line.product_id
                    )
                    if child_line:
                        sum_qty += child_line.quantity
                        sum_price += child_line.unit_price * child_line.quantity
                        sum_margin_price += child_line.margin_price
                        count += 1

                if sum_qty > 0:
                    line.quantity = sum_qty
                    line.unit_price = sum_price / sum_qty if sum_qty else 0
                    line.margin_percent = sum_margin_price / count



    @api.depends('unit_price', 'margin_price', 'margin_percent', 'quantity')
    def _compute_prices(self):
        """Simplified price calculation in single method"""
        for line in self:
            # Calculate sale price based on which margin field was changed last
            if line.margin_price:
                line.sale_price = line.unit_price + line.margin_price
                line.margin_percent = (line.margin_price / line.unit_price * 100) if line.unit_price else 0
            elif line.margin_percent:
                margin_amount = (line.unit_price * line.margin_percent) / 100
                line.sale_price = line.unit_price + margin_amount
                line.margin_price = margin_amount
            else:
                line.sale_price = line.unit_price
                line.margin_price = 0
                line.margin_percent = 0

            # Calculate subtotal
            line.subtotal = line.quantity * line.sale_price

    @api.onchange('margin_price')
    def _onchange_margin_price(self):
        """Clear percent when value is entered"""
        if self.margin_price:
            self.margin_percent = 0

    @api.onchange('margin_percent')
    def _onchange_margin_percent(self):
        """Clear value when percent is entered"""
        if self.margin_percent:
            self.margin_price = 0

    @api.constrains('margin_percent')
    def _check_margin_percent(self):
        for line in self:
            if line.margin_percent < -100:
                raise ValidationError(_("Margin percentage cannot be less than -100%"))

    @api.constrains('margin_price')
    def _check_margin_price(self):
        for line in self:
            if line.margin_price < -line.unit_price:
                raise ValidationError(_("Margin amount cannot make sales price negative"))


class BudgetOtherCostLine(models.Model):
    _name = 'budget.other.cost.line'
    _description = 'Budget Cost Line (Services & Expenses)'

    budget_id = fields.Many2one('budget.management', string='Budget Reference', ondelete='cascade')
    product_id = fields.Many2one(
        'product.product',
        string='Cost Item',
        domain="[('type', '=', 'service')]",
        help="Select a service-type product"
    )
    cost_type = fields.Many2one(
        'budget.costing.type',
        string='Cost Type',
        help='Select a costing type'
    )
    account_id = fields.Many2one(
        'account.account',
        string='Expense Account',
        domain="[('account_type', 'in', ('expense', 'expense_depreciation', 'expense_direct_cost'))]",
        help="Accounting entry for this cost"
    )
    quantity = fields.Float(string='Quantity', default=1.0, compute='_compute_quantity', store=True, recursive=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price', digits='Product Price')


    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
        digits='Product Price'
    )

    created_budgeted_line_ids = fields.One2many(
        'other.cost.budgeted.line',
        'original_budget_other_cost_line_id',
        string='Created Planned Lines'
    )

    def unlink(self):
        for line in self:
            cost_info = {
                'product_id': line.product_id.id,
                'cost_type': line.cost_type.id,
                'account_id': line.account_id.id
            }
            parent = line.budget_id.merged_from_budget_id

            if parent:
                for cost_line in parent.other_cost_line_ids:
                    if (cost_line.product_id.id == cost_info['product_id'] and
                            cost_line.name == cost_info['cost_type'] and
                            cost_line.account_id.id == cost_info['account_id']):
                        current_qty = cost_line.quantity - line.quantity
                        if current_qty == 0:
                            cost_line.unlink()
                        else:
                            cost_line.quantity = current_qty

        return super().unlink()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        # Prepare all parent updates in a single operation
        parent_updates = []
        for record, vals in zip(records, vals_list):
            parent = record.budget_id.merged_from_budget_id
            if not parent:
                continue

            # Check if this cost line already exists in parent
            existing_line = parent.other_cost_line_ids.filtered(
                lambda l: (l.product_id.id == vals.get('product_id') and
                           l.cost_type == vals.get('cost_type') and
                           l.account_id.id == vals.get('account_id'))
            )

            if not existing_line:
                parent_updates.append({
                    'product_id': vals.get('product_id'),
                    'cost_type': vals.get('cost_type'),
                    'account_id': vals.get('account_id'),
                    'quantity': vals.get('quantity', 1.0),
                    'uom_id': vals.get('uom_id'),
                    'unit_price': vals.get('unit_price', 0),
                    'budget_id': parent.id
                })

        # Create all missing lines in one operation
        if parent_updates:
            self.env['budget.other.cost.line'].create(parent_updates)

        return records

    @api.depends('budget_id.merged_budget_ids.other_cost_line_ids.product_id',
                 'budget_id.merged_budget_ids.other_cost_line_ids.cost_type',
                 'budget_id.merged_budget_ids.other_cost_line_ids.account_id',
                 'budget_id.merged_budget_ids.other_cost_line_ids.quantity',
                 'budget_id.merged_budget_ids.other_cost_line_ids.unit_price')
    def _compute_quantity(self):
        for line in self:
            if line.budget_id.merged_budget_ids:
                sum_qty = 0
                sum_price = 0
                count = 0

                for child_budget in line.budget_id.merged_budget_ids:
                    child_lines = child_budget.other_cost_line_ids.filtered(
                        lambda l: (l.product_id.id == line.product_id.id and
                                   l.cost_type.id == line.cost_type.id and
                                   l.account_id.id == line.account_id.id)
                    )
                    for child_line in child_lines:
                        sum_qty += child_line.quantity
                        sum_price += child_line.unit_price * child_line.quantity
                        count += 1

                if sum_qty > 0:
                    line.quantity = sum_qty
                    line.unit_price = sum_price / sum_qty if sum_qty else 0


    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.standard_price
            if self.product_id.property_account_expense_id:
                self.account_id = self.product_id.property_account_expense_id
            elif self.product_id.categ_id.property_account_expense_categ_id:
                self.account_id = self.product_id.categ_id.property_account_expense_categ_id

    def action_open_plan_wizard(self):
        self.ensure_one()
        total_planned_amount = sum(
            self.created_budgeted_line_ids.mapped('unit_price')
        )
        remaining_amount = self.unit_price - total_planned_amount
        return {
            'type': 'ir.actions.act_window',
            'name': 'Plan Consumption',
            'res_model': 'budget.plan.other.cost.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_budget_line_id': self.id,
                'default_product_id': self.product_id.id,
                'default_cost_type': self.cost_type.id,
                'default_account_id': self.account_id.id,
                'default_quantity': self.quantity,
                'default_uom_id': self.uom_id.id,
                'default_unit_price': remaining_amount,
                'default_budget_id': self.budget_id.id,
            }
        }

class BudgetMaterialConsumptionLine(models.Model):
    _name = 'budget.material.consumption.line'
    _description = 'Budget Material Consumption Line'

    budget_id = fields.Many2one('budget.management', string='Budget Reference', ondelete='cascade')
    product_id = fields.Many2one(
        'product.product',
        string='Material Item',
    )
    item_origin = fields.Selection(
        [('local', 'Local'), ('foreign', 'Foreign')],
        string='Item Origin',
        default='local',
        help='Indicates whether this product is Local or Foreign'
    )
    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)

    quantity = fields.Float(string='Quantity', default=1.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price', digits='Product Price')


    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
        digits='Product Price'
    )

    original_budget_raw_material_line_id = fields.Many2one(
        'budget.raw.material.line',
        string='Original Budget Line',
        readonly=True
    )


    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.standard_price


class OtherCostBudgetedLine(models.Model):
    _name = 'other.cost.budgeted.line'
    _description = 'Budgeted Cost Line (Services & Expenses)'

    budget_id = fields.Many2one('budget.management', string='Budget Reference', ondelete='cascade')
    cost_type = fields.Many2one(
        'budget.costing.type',
        string='Cost Type',
        help='Select a costing type'
    )
    product_id = fields.Many2one(
        'product.product',
        string='Cost Item',
        domain="[('type', '=', 'service')]",
        help="Select a service-type product"
    )

    account_id = fields.Many2one(
        'account.account',
        string='Expense Account',
        domain="[('account_type', 'in', ('expense', 'expense_depreciation', 'expense_direct_cost'))]",
        help="Accounting entry for this cost"
    )
    date_from = fields.Date(string='From Date', default=lambda self: date.today().replace(day=1))
    date_to = fields.Date(string='To Date', default=lambda self: date.today())

    quantity = fields.Float(string='Quantity', default=1.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price', digits='Product Price')


    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
        digits='Product Price'
    )

    original_budget_other_cost_line_id = fields.Many2one(
        'budget.other.cost.line',
        string='Original Budget Line',
        readonly=True
    )

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.standard_price
            if self.product_id.property_account_expense_id:
                self.account_id = self.product_id.property_account_expense_id
            elif self.product_id.categ_id.property_account_expense_categ_id:
                self.account_id = self.product_id.categ_id.property_account_expense_categ_id
