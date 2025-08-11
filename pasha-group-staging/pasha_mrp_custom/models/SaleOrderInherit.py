from email.policy import default

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrderInherit(models.Model):
    _inherit = 'sale.order'

    planning_ids = fields.One2many(
        'so.production.planning',
        'sale_order_id',
        string='Planning'
    )

    planning_count = fields.Integer(
        string='Planning Count',
        compute='_compute_planning_count'
    )
    is_project_created = fields.Boolean(string="Is Project Created?", default=False)
    is_project_closed = fields.Boolean(string="Is Project Closed?", default=False)

    def _compute_planning_count(self):
        for order in self:
            order.planning_count = len(order.planning_ids)

    def action_view_plannings(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Plannings'),
            'res_model': 'so.production.planning',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.planning_ids.ids)],
            'context': {
                'default_sale_order_id': self.id,
            }
        }

    def action_create_planning(self):
        self.ensure_one()
        planning_vals = {
            'sale_order_id': self.id,
        }
        planning = self.env['so.production.planning'].create(planning_vals)

        planning._onchange_sale_order()
        return {
            'name': _('planning'),
            'type': 'ir.actions.act_window',
            'res_model': 'so.production.planning',
            'res_id': planning.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_close_project(self):
        for rec in self:
            if rec.project_id:
                rec.project_id.write({'stage_id': 3})
                rec.is_project_closed = True

    # @api.model_create_multi
    # def create(self, vals_list):
    #     # First create the sale orders without handling projects
    #     orders = super(SaleOrderInherit, self).create(vals_list)
    #
    #     # Now handle project creation for each order
    #     for order in orders:
    #         if not order.project_id:
    #             self._create_project_for_so(order)
    #
    #     return orders
    #
    # def write(self, vals):
    #     # Handle project removal case
    #     if 'project_id' in vals and not vals['project_id']:
    #         for order in self:
    #             self._create_project_for_so(order)
    #             vals['project_id'] = order.project_id.id
    #
    #     return super(SaleOrderInherit, self).write(vals)
    #
    # def _create_project_for_so(self, order):
    #     """Helper method to create project for sale order"""
    #     if not order.partner_id:
    #         raise UserError(_("Customer is required to create a project."))
    #
    #     # Use the actual SO name now that it's created
    #     project_name = f"{order.partner_id.name} - {order.name}"
    #
    #     # Check for existing project with the same name
    #     existing_project = self.env['project.project'].search([
    #         ('name', '=', project_name)
    #     ], limit=1)
    #
    #     if existing_project:
    #         order.project_id = existing_project
    #     else:
    #         # Create new project
    #         project_vals = {
    #             'name': project_name,
    #             'partner_id': order.partner_id.id,
    #             # Add any other default project values you need
    #         }
    #         project = self.env['project.project'].create(project_vals)
    #         order.project_id = project
    #     return True