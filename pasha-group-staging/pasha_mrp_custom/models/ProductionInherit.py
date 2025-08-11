from openpyxl.styles.builtins import total

from odoo import models, fields, api, _
from odoo.api import readonly
from odoo.exceptions import UserError
import math

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    scrap_reproduction_count = fields.Integer(
        compute='_compute_scrap_reproduction_count',
        string='Reproduction Count'
    )
    parent_mo_id = fields.Many2one(
        'mrp.production',
        string='Parent Manufacturing Order',
        readonly=True
    )

    scrap_reproduction_ids = fields.One2many(
        'mrp.production',
        'parent_mo_id',
        string='Reproduction Scraps'
    )

    is_sr_created = fields.Boolean(string='Is SR Created', default=False, readonly=True, copy=False)

    store_requisition_count = fields.Integer(
        string="Store Requisition Count",
        compute="_compute_store_requisition_count"
    )

    def _compute_store_requisition_count(self):
        for rec in self:
            rec.store_requisition_count = self.env['requisition.master'].sudo().search_count([
                ('mo_origin', '=', rec.name), ('requisition_type', '=', 'use')
            ])

    def action_view_sr_requisition(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': _('Store Requisition'),
            'view_mode': 'list,form',
            'res_model': 'requisition.master',
            'domain': [('mo_origin', '=', self.name), ('requisition_type', '=', 'use')],
            'target': 'current',
            'context': "{'create': False}",
        }


    def _compute_scrap_reproduction_count(self):
        for mo in self:
            mo.scrap_reproduction_count = self.env['mrp.production'].search_count([
                ('parent_mo_id', '=', mo.id),
            ])

    def action_view_reproductions(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Merged Budgets',
            'res_model': 'mrp.production',
            'domain': [('id', 'in', self.scrap_reproduction_ids.ids)],
            'view_mode': 'list,form',
            'target': 'current',
        }

    repair_order_ids = fields.One2many(
        'repair.order',
        'production_id',
        string='Repair Orders'
    )

    repair_order_count = fields.Integer(
        compute='_compute_repair_order_count',
        string='Repair Orders Count'
    )

    def _compute_repair_order_count(self):
        for mo in self:
            mo.repair_order_count = len(mo.repair_order_ids)

    def action_create_repair(self):
        self.ensure_one()
        # Create repair order
        repair = self.env['repair.order'].create({
            'product_id': self.product_id.id,
            # 'product_qty': 1,  # Default to 1, can be changed
            # 'product_uom': self.product_uom_id.id,
            'production_id': self.id,
            # 'location_id': self.location_src_id.id,
            # 'location_dest_id': self.location_dest_id.id,
            # 'partner_id': self.partner_id.id if self.partner_id else False,
            # 'name': f"Repair for {self.name}",
            # 'invoice_method': 'none',  # Change as needed
        })

        # Open the repair order
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'repair.order',
            'view_mode': 'form',
            'res_id': repair.id,
            'target': 'current',
            'context': {'default_production_id': self.id},
        }

    def action_create_budget_store_requisition(self):
        RequisitionMaster = self.env['requisition.master']
        # RequisitionLine = self.env['requisition.product.service']

        for production in self:
            product_lines = []

            for move in production.move_raw_ids.filtered(lambda m: m.product_id.type in ['product', 'consu']):
                product = move.product_id

                # product_qty_required = move.product_uom_qty
                # Get virtual_available (via forecast report logic)
                # forecast = product.with_context(
                #     warehouse=production.location_src_id.warehouse_id.id).action_product_forecast_report()
                # virtual_available = forecast.get('virtual_available', 0.0)
                # required_qty = product_qty_required - virtual_available

                required_qty = abs(move.forecast_availability)

                if required_qty > 0 and (move.forecast_availability < 0):
                    product_lines.append((0, 0, {
                        'product_id': product.id,
                        'mo_origin': production.name,
                        'product_qty': required_qty,
                        'product_uom_id': move.product_uom.id,
                    }))

                    production.is_sr_created = True

            if not product_lines:
                raise UserError(_("All required raw materials are available. No requisition necessary."))

            requisition = RequisitionMaster.create({
                'requisition_type': 'use',
                'mo_origin': production.name,
                'project_id': production.project_id.id if production.project_id else False,
                'product_service_req_id': product_lines,
                'company_id': production.company_id.id,
                # Add any other necessary fields: requester, warehouse, etc.
            })
            requisition._compute_get_budget_domain()

            # Optionally link back to MRP
            # production.write({'store_requisition_id': requisition.id})

            return {
                # 'name': _('Store Requisition'),
                'view_mode': 'form',
                'res_model': 'requisition.master',
                'type': 'ir.actions.act_window',
                'res_id': requisition.id,
            }

    def action_view_repairs(self):
        self.ensure_one()
        action = self.env.ref('repair.action_repair_order_tree').read()[0]
        action['domain'] = [('production_id', '=', self.id)]
        action['context'] = {'default_production_id': self.id}
        return action

class InheritMasterRequisitionLine(models.Model):
    _inherit = 'requisition.product.service'

    mo_origin = fields.Char(string='MO Reference', copy=False, readonly=True)

class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    mo_origin = fields.Char(string='Manufacturing Order Ref', copy=False, readonly=True)
