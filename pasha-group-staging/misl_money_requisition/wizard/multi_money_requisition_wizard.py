from odoo import models, fields, api, _
from odoo.exceptions import UserError


class RequisitionWizard(models.TransientModel):
    _name = 'multi.money.requisition.wizard'
    _description = 'Multi Money Requisition'

    line_ids = fields.One2many(
        "money.req.wizard.line", "requisition_id", copy=True
    )

    initiator_id = fields.Many2one(
        "res.users", string="Creator", default=lambda self: self.env.user, readonly=True)

    purchase_requisition_ids = fields.Many2many(
        'requisition.master',
        string="Selected Requisitions",
        domain=[('state', '=', 'approved')],
        default=lambda self: self.env.context.get('default_requisition_ids', [])
    )
    project_id = fields.Many2one(
        'project.project',
        string='Project',  default=lambda self: self.env.context.get('default_project_id', False)
    )

    total_amount = fields.Float("Total Amount", compute='_compute_total_amount')

    @api.depends("line_ids", "line_ids.money_amount")
    def _compute_total_amount(self):
        for rec in self:
            rec.total_amount = sum(line.money_amount for line in rec.line_ids)


    # prod lines get and added as loaded from mr:

    @api.onchange("purchase_requisition_ids")
    def onchange_purchase_requisition_ids(self):
        for rec in self:
            if rec.purchase_requisition_ids:
                # Prepare line values for all selected requisitions
                line_dict_list = []
                for requisition in rec.purchase_requisition_ids:
                    line_dict_list.extend(self._prepare_requisition_line_vals(requisition))

                # Clear previous lines and add new ones
                rec.line_ids = [(6, 0, [])]
                rec.line_ids = [(0, 0, line) for line in line_dict_list]

            else:
                rec.line_ids = [(6, 0, [])]
                rec.purchase_requisition_ids = False

    def _prepare_requisition_line_vals(self, requisition):
        """Prepares line values for the wizard based on selected requisitions."""
        line_dict_list = []
        # for line in requisition.product_service_req_id:
        for line in requisition.product_service_money_req_ids:
            actual_remaining = line.product_qty - sum(line.money_money_requisition_line_ids.filtered(
                # actual_remaining = line.product_qty - sum(line.product_service_money_req_ids.filtered(
                # lambda l: l.requisition_id.state != 'cancel' and l.money_requisition_id.iou_requisition_type in ('money',)).mapped('product_qty'))
                lambda l: l.requisition_id.state != 'cancel').mapped('product_qty'))

            if actual_remaining == 0:
                pass
            if actual_remaining > 0:  # Ensure only non-zero remaining quantities are added
                line_dict_list.append({
                    "product_id": line.product_id.id,
                    "product_uom_id": line.product_uom_id.id,
                    "product_qty": actual_remaining,
                    "requisition_id": requisition.id,  # Linking line to the correct requisition
                    "price_unit": line.unit_price,
                    "reason": line.reason,
                    "money_requisition_lines_id": line._origin.id,
                    # "periodic_budget_qty": line.periodic_budget_qty,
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

    # money requisition creation passed from purchase requisitions:
    def action_create_money_requisition(self):
        """Create a single/Multi Money Requisition using only remaining quantities from Purchase Requisition."""
        if not self.purchase_requisition_ids:
            raise UserError(_("No requisitions selected!"))

        money_requisition_model = self.env['money.requisition']

        # Dictionary to track remaining quantities per Purchase Store Requisition line
        remaining_qty_map = {}
        for req in self.purchase_requisition_ids:
            for line in req.product_service_req_id:
                # for line in req.product_service_money_req_ids:
                total_requested_qty = sum(
                    line.money_money_requisition_line_ids.filtered(
                        lambda
                            # l: l.requisition_id.state != 'cancel' and l.money_requisition_id.iou_requisition_type in ('money')).mapped('product_qty'))
                            l: l.requisition_id.state != 'cancel').mapped('product_qty'))
                remaining_qty = line.product_qty - total_requested_qty
                remaining_qty_map[line.id] = remaining_qty

        all_lines = []
        for line in self.line_ids:
            if remaining_qty > 0:
                all_lines.append({
                    'product_id': line.product_id.id,
                    'product_qty': line.product_qty,
                    'product_uom_id': line.product_uom_id.id,
                    'reason': line.reason,
                    'price_unit': line.price_unit,
                    'money_requisition_lines_id': line.money_requisition_lines_id.id
                })

        if not all_lines:
            raise UserError(_("No remaining quantity is available for the selected requisition lines."))

        employee_ids = self.purchase_requisition_ids.mapped('employee_id.id')

        # Create the merged money requisition
        money_requisition = money_requisition_model.create([{
            # 'name': 'Merged Money Requisition',
            'state': 'draft',
            'employee_id': employee_ids[0] if employee_ids and all(
                eid == employee_ids[0] for eid in employee_ids) else False,
            'company_id': self.purchase_requisition_ids[0].company_id.id,
            'purchase_requisition_reference_ids': self.purchase_requisition_ids,
            'product_service_money_req_ids': [(0, 0, line) for line in all_lines],
            'project_id': self.project_id.id if self.project_id else False,
            'is_from_wizard':True
        }])

        return {
            'type': 'ir.actions.act_window',
            # 'name': 'Money Requisition',
            'res_model': 'money.requisition',
            'view_mode': 'form',
            'res_id': money_requisition.id,
            'view_id': self.env.ref('misl_money_requisition.money_requisition_master_form').id,
            # 'domain': [('id', '=', money_requisition.id), ('requisition_type', '=', 'money')],
            'domain': [('id', '=', money_requisition.id)],
            'target': 'current',
            # 'tag': 'reload'
        }


class ProdServWizardLine(models.TransientModel):
    _name = 'money.req.wizard.line'
    _description = 'Multi Money Requisition'

    requisition_id = fields.Many2one('multi.money.requisition.wizard', ondelete='cascade')
    product_id = fields.Many2one('product.product', 'Item', required=True)
    default_code = fields.Char(related='product_id.default_code', string="Internal Reference")
    money_requisition_lines_id = fields.Many2one('requisition.product.service', 'Store Requisition Line')
    product_qty = fields.Float('Requesting Quantity', digits='Product Unit of Measure', default=1, required=True)
    product_uom_id = fields.Many2one('uom.uom', string='UoM', required=True)
    reason = fields.Char(string="Reason")
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True,
    )
    company_currency = fields.Many2one("res.currency", string='Currency', compute="_compute_company_currency",
                                       compute_sudo=True)
    money_amount = fields.Monetary('Subtotal', currency_field='company_currency',
                                   default=0.0, required=True, compute='_compute_money_amount')
    price_unit = fields.Float('Unit Price')

    @api.depends('company_id')
    def _compute_company_currency(self):
        for lead_money in self:
            if not lead_money.company_id:
                lead_money.company_currency = self.env.company.currency_id
            else:
                lead_money.company_currency = lead_money.company_id.currency_id

    @api.depends('price_unit', 'product_qty')
    def _compute_money_amount(self):
        for rec in self:
            rec.money_amount = rec.price_unit * rec.product_qty


