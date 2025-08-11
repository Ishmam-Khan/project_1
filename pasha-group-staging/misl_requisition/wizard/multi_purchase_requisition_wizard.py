from odoo import models, fields, api, _
from odoo.api import readonly
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError


class RequisitionWizard(models.TransientModel):
    _name = 'multi.purchase.requisition.wizard'
    _description = 'Multi Purchase Requisition'

    products_service_line_ids = fields.One2many(
        "purchase.req.wizard.line", "requisition_id", copy=True
    )

    warehouse_id = fields.Many2one('stock.warehouse', 'Source-Warehouse',
                                   default=lambda self: self.env.context.get('default_warehouse_id', False))

    requesting_warehouse = fields.Many2one(
        "stock.warehouse",
        string="Destination Warehouse",
        default=lambda self: self.env.context.get('default_requesting_warehouse', False)
    )
    location_id = fields.Many2one(
        "stock.location",
        string="Destination Location",
    )
    initiator_id = fields.Many2one(
        "res.users", string="Creator", default=lambda self: self.env.user, readonly=True)
    description = fields.Text(string="Reason")

    master_requisition_ids = fields.Many2many(
        'requisition.master',
        string="Selected Requisitions",
        domain=[('state', '=', 'approved')],
        default=lambda self: self.env.context.get('default_requisition_ids', [])
    )
    project_id = fields.Many2one('project.project', string='Project')

    requisition_type = fields.Selection(
        [
            ("use", "Store"),
            ("inventory", "Inventory"),
            ("purchase", "Purchase"),
            ("recruit", "Manpower"),
            ("money", "Money"),
        ],
        default="purchase",
        string="Requisition Type",
        required=True
    )

    # prod lines get and added as loaded from mr:

    @api.onchange("master_requisition_ids")
    def onchange_master_requisition_ids(self):
        for rec in self:
            if rec.requisition_type != "use":
                req_type = rec.requisition_type
                if rec.master_requisition_ids:
                    # rec.method = rec.master_requisition_ids[0].method
                    # rec.description = rec.master_requisition_ids[0].description

                    # Prepare line values for all selected requisitions
                    line_dict_list = []
                    for requisition in rec.master_requisition_ids:
                        line_dict_list.extend(self._prepare_requisition_line_vals(requisition))

                    # Clear previous lines and add new ones
                    rec.products_service_line_ids = [(6, 0, [])]
                    rec.products_service_line_ids = [(0, 0, line) for line in line_dict_list]

                    # rec.requester_department_id = rec.master_requisition_ids[0].requester_department_id.id
                    # rec.date_required = rec.master_requisition_ids[0].date_required
                else:
                    rec.products_service_line_ids = [(6, 0, [])]
                    rec.master_requisition_ids = False
                    rec.requisition_type = req_type

    def _prepare_requisition_line_vals(self, requisition):
        """Prepares line values for the wizard based on selected requisitions."""
        line_dict_list = []
        for line in requisition.product_service_req_id:
            # actual_remaining = line.product_qty - sum(line.requisition_line_ids.filtered(
            #     lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in (
            #     'purchase', 'inventory')).mapped('product_qty'))
            #
            # if actual_remaining == 0:
            #     pass

            ''' [NOTE: if actual_remaining > 0: ]
                   # for project requirement actual_remaining and relevant code lines is commented,
                   because from now on purchase requisition can be created as many time as user wish against
                   a store requisition
                   but
                   from store to inventory requisition creation will be dependent on used vs remaining calculations 
            '''
            # if actual_remaining > 0:  # Ensure only non-zero remaining quantities are added
            line_dict_list.append({
                "product_id": line.product_id.id,
                "product_uom_id": line.product_uom_id.id,
                # "product_qty": actual_remaining,
                "product_qty": line.product_qty,
                "requisition_id": requisition.id,

                "reason": line.reason,
                # "purpose": line.purpose,
                "master_requisition_line_id": line._origin.id,
            })
        return line_dict_list

    def _get_default_warehouse(self):
        for record in self:
            employee = self.env["hr.employee"].search([("user_id", "=", record.create_uid.id)], limit=1)
            if employee:
                warehouse = self.env["stock.warehouse"].search(
                    [], limit=1
                )
                record.requesting_warehouse = warehouse.id if warehouse else False

            else:
                record.requesting_warehouse = False

    def action_create_purchase_requisition(self):
        if not self.master_requisition_ids:
            raise UserError(_("No requisitions selected!"))

        purchase_requisition_model = self.env['requisition.master']

        # Dictionary to track remaining quantities per Store Requisition line
        remaining_qty_map = {}
        for req in self.master_requisition_ids:
            for line in req.product_service_req_id:
                # total_requested_qty = sum(line.requisition_line_ids.filtered(lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')).mapped('product_qty'))
                total_requested_qty = sum(
                    line.requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('inventory')
                    ).mapped('product_qty')
                )
                remaining_qty = line.product_qty - total_requested_qty
                remaining_qty_map[line.id] = remaining_qty

        all_lines = []
        for line in self.products_service_line_ids:
            ''' [NOTE: if remaining_qty > 0: ]
                # for project requirement this line is commented,
                because from now on purchase requisition can be created as many time as user wish against a store
                requisition but from store to inventory requisition creation will be dependent on used vs remaining
                 calculations 
            '''
            # if remaining_qty > 0: # for project requirement this line is commented
            all_lines.append({
                'product_id': line.product_id.id,
                'product_qty': line.product_qty,
                'product_uom_id': line.product_uom_id.id,
                'reason': line.reason,
                'master_requisition_line_id': line.master_requisition_line_id.id
            })

        if not all_lines:
            raise UserError(_("No Remaining quantity/Requisition Line is available for the selected requisition lines."))

        # Create the merged purchase requisition
        purchase_requisition = purchase_requisition_model.create({
            # 'name': 'Merged Purchase Requisition',
            'state': 'draft',
            'initiator_id': self.env.user.id,
            'employee_id': self.env["hr.employee"].search([("user_id", "=", self.env.user.id)], limit=1).id,
            'company_id': self.master_requisition_ids[0].company_id.id,
            "requisition_type": self.requisition_type,
            'requesting_warehouse': self.requesting_warehouse.id,
            'location_id': self.location_id.id,

            'project_id': self.project_id.id,
            'description': self.description if  len(self.master_requisition_ids) == 1 else False,

            'master_requisition_linked_ids': self.master_requisition_ids,
            'product_service_req_id': [(0, 0, line) for line in all_lines],
            'is_from_sr_wizard': True,
        })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Requisition',
            'res_model': 'requisition.master',
            'view_mode': 'form',
            'res_id': purchase_requisition.id,
            'view_id': self.env.ref('misl_requisition.requisition_master_form').id,
            'domain': [('id', '=', purchase_requisition.id), ('requisition_type', '=', 'purchase')],
            'target': 'main',
            'tag': 'reload'
        }

    # inventory requisition creation passed from Store Requisitions:
    def action_create_inventory_requisition(self):
        """Create a single/multi Purchase Requisition using only remaining quantities from Store Requisition."""
        if not self.master_requisition_ids:
            raise UserError(_("No requisitions selected!"))

        inventory_requisition_model = self.env['requisition.master']

        # Dictionary to track remaining quantities per Store Requisition line
        remaining_qty_map = {}
        for req in self.master_requisition_ids:
            for line in req.product_service_req_id:
                # total_requested_qty = sum(line.requisition_line_ids.filtered(lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')).mapped('product_qty'))
                total_requested_qty = sum(
                    line.requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('inventory')
                    ).mapped('product_qty')
                )
                remaining_qty = line.product_qty - total_requested_qty
                remaining_qty_map[line.id] = remaining_qty

        all_lines = []
        for line in self.products_service_line_ids:
            if remaining_qty > 0:
                all_lines.append({
                    'product_id': line.product_id.id,
                    'product_qty': line.product_qty,
                    'product_uom_id': line.product_uom_id.id,
                    'reason': line.reason,
                    'master_requisition_line_id': line.master_requisition_line_id.id
                })

        if not all_lines:
            raise UserError(_("No Remaining quantity/Requisition Line is available for the selected requisition lines."))

        employee_ids = self.master_requisition_ids.mapped('employee_id.id')

        # Create the merged purchase requisition
        inventory_requisition = inventory_requisition_model.create({
            'name': 'Merged Inventory Requisition',
            'state': 'draft',
            'employee_id': employee_ids[0] if employee_ids and all(
                eid == employee_ids[0] for eid in employee_ids) else False,
            'company_id': self.master_requisition_ids[0].company_id.id,
            "requisition_type": self.requisition_type,
            'warehouse_id': self.warehouse_id.id,
            'requesting_warehouse': self.requesting_warehouse.id,
            'location_id': self.location_id.id,
            'master_requisition_linked_ids': self.master_requisition_ids,
            'product_service_req_id': [(0, 0, line) for line in all_lines],
        })

        # Checking each parent store requisition if all lines are consumed
        for store_req in self.master_requisition_ids:
            all_consumed = True
            for line in store_req.product_service_req_id:
                # total_used = sum(line.requisition_line_ids.filtered(lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')).mapped('product_qty'))
                total_used = sum(
                    line.requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state != 'cancel' and
                                  l.requisition_type in ('inventory')
                    ).mapped('product_qty')
                )
                if line.product_qty - total_used > 0:
                    all_consumed = False
                    break

            if all_consumed:
                # raise UserError(
                #     _("Inventory requisition already exists.\nNow You can Transfer that Existed Inventory Requisition"))
                store_req.write({'state': 'closed'})

        return {
            'type': 'ir.actions.act_window',
            'name': 'Inventory Requisition',
            'res_model': 'requisition.master',
            'view_mode': 'form',
            'res_id': inventory_requisition.id,
            'view_id': self.env.ref('misl_requisition.requisition_master_form').id,
            'domain': [('id', '=', inventory_requisition.id), ('requisition_type', '=', 'inventory')],
            'target': 'main',
            'tag': 'reload'
        }


class ProdServWizardLine(models.TransientModel):
    _name = 'purchase.req.wizard.line'
    _description = 'Multi Purchase Requisition'

    requisition_id = fields.Many2one('multi.purchase.requisition.wizard', ondelete='cascade')
    product_id = fields.Many2one('product.product', 'Item', required=True)
    default_code = fields.Char(related='product_id.default_code', string="Internal Reference")
    master_requisition_line_id = fields.Many2one('requisition.product.service', 'Store Requisition Line')
    product_qty = fields.Float('Requesting Quantity', digits='Product Unit of Measure', default=1, required=True)
    product_uom_id = fields.Many2one('uom.uom', string='UoM', required=True)
    reason = fields.Char(string="Reason")

    # def unlink(self):
    #     requisitions_to_update = self.mapped('requisition_id')
    #     res = super(ProdServWizardLine, self).unlink()
    #
    #     for req in requisitions_to_update:
    #         existing_products = req.products_service_line_ids.mapped('product_id')
    #         req.master_requisition_ids = [(6, 0, [p.id for p in existing_products])]
    #     return res
