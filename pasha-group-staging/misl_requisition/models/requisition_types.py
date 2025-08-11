from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class ProductServiceRequisition(models.Model):
    """This model is responsible for product and service requisition related data and workflows."""
    _name = 'requisition.product.service'
    _order = 'id'
    _description = 'This model is used for product and service requisition management.'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "requisition_id"

    def _default_employee(self):
        return self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)

    requisition_id = fields.Many2one('requisition.master', ondelete='cascade')
    master_requisition_id = fields.Many2one('requisition.master', related='master_requisition_line_id.requisition_id', string='Store Requisition Ref')
    requisition_reference = fields.Char(related="requisition_id.name")

    employee_id = fields.Many2one('hr.employee', 'Requisitioner', related='requisition_id.employee_id')
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company, index=True,
                                 readonly=True)

    requisition_type = fields.Selection(related='requisition_id.requisition_type', string='Requisition Type')

    product_id = fields.Many2one('product.product', 'Item', required=True,)
    default_code = fields.Char(related='product_id.default_code', string="Internal Reference")
    description = fields.Many2many(related='product_id.product_template_variant_value_ids', string="Description")
    budget_product_qty = fields.Float('Quantity of Budget', default=0.0, compute="_compute_budget_product_qty",
                                      store=True)
    store_consumed_qty = fields.Float(string="SR Consumed Qty")
    product_qty = fields.Float('Requesting Quantity', digits='Product Unit of Measure', default=1, required=True)
    budget_qty = fields.Float('Budget Quantity', digits='Product Unit of Measure')
    rem_budget_qty = fields.Float('Remaining Budget Quantity', digits='Product Unit of Measure')
    remaining_qty = fields.Float('Remaining Quantity', digits='Product Unit of Measure',
                                 compute='_compute_remaining_qty', store=True)
    received_qty = fields.Float('Received Qty', digits='Product Unit of Measure',
                                compute='_compute_qty_delivered', store=True, recursive=True)
    purchase_order_qty = fields.Float(string='Purchase Order Quantity', compute='_check_purchase_order_qty',
                                      store="True", default=0.0)  # Field to store purchase order quantity

    product_uom_id = fields.Many2one('uom.uom', string='UoM', required=True)
    delivery_date = fields.Date(string='Receiving Date')
    reason = fields.Char(string="Reason")
    purchase_line_ids = fields.One2many('purchase.order.line', 'custom_requisition_line_id', string='Purchase lines')
    move_ids = fields.One2many('stock.move', 'requisition_line_id', string='Stock Moves')
    master_requisition_line_id = fields.Many2one('requisition.product.service', string='Store Requisition Line Id',domain="[('product_id', '=', product_id), ('requisition_type', '=', 'use'), ('requisition_id.state', 'in', ('approved', 'closed')), ('qty_in_hand', '>', 0)]")
    requisition_line_ids = fields.One2many('requisition.product.service', 'master_requisition_line_id',
                                           string='Requisition Line Ids',
                                           help='Requisition Line Ids that belongs to a Store Requisition line id')

    qty_in_hand = fields.Float(string='Quantity In Hand', digits='Product Unit of Measure')
    purpose = fields.Char('Purpose')
    on_hand_qty = fields.Float(string='On Hand Quantity', digits='Product Unit of Measure', compute="_get_project_on_hand_qty", store=True)
    #
    overall_received_qty = fields.Float(string='Overall Received Quantity (Project)', digits='Product Unit of Measure', compute="_get_overall_received_qty")

    @api.depends('requisition_id.budget_id', 'product_id')
    def _compute_budget_product_qty(self):
        for rec in self:
            qty = 0.0
            budget_id = rec.requisition_id.budget_id.id
            product_id = rec.product_id.id

            if budget_id and product_id:
                # First check in raw material budget lines
                raw_budget_line = self.env['budget.raw.material.line'].search([
                    ('budget_id', '=', budget_id),
                    ('product_id', '=', product_id)
                ], limit=1)

                if raw_budget_line:
                    qty = raw_budget_line.quantity
                    rec.budget_product_qty = qty

                else:
                    other_budget_line = self.env['budget.other.product.line'].search([
                        ('budget_id', '=', budget_id),
                        ('product_id', '=', product_id)
                    ], limit=1)
                    if other_budget_line:
                        qty = other_budget_line.quantity
                        rec.budget_product_qty = qty

    def _get_overall_received_qty(self):
        for rec in self:

            received_qty = sum(
                self.env['stock.move.line'].search([
                    ('product_id', '=', rec.product_id.id),
                    ('state', '=', 'done'),
                    ('location_dest_id', '=', rec.requisition_id.requesting_warehouse.lot_stock_id.id)
                ]).mapped('quantity')
            )
            rec.overall_received_qty = received_qty

    @api.depends('requisition_id.location_id', 'product_id')
    def _get_project_on_hand_qty(self):
        for rec in self:
            available_lines = self.env['stock.quant'].sudo().search([('product_id', '=', rec.product_id.id),
                                                            ('location_id', '=', rec.requisition_id.location_id.id)])
            available_qty = sum(available_lines.mapped('quantity'))
            rec.on_hand_qty = available_qty


    # @api.depends("master_requisition_line_id", "purchase_line_ids")
    @api.depends("purchase_line_ids")
    def _check_purchase_order_qty(self):
        for line in self:
            # Initialize the purchase order quantity to zero
            total_qty = 0.0

            # Iterate over related purchase lines and sum their quantities
            for purchase_line in line.purchase_line_ids:
                if purchase_line.order_id.state != 'cancel':
                    total_qty += purchase_line.product_qty  # Summing up the product quantities from the related purchase line IDs

            # Set the total quantity as the purchase order quantity
            line.purchase_order_qty = total_qty

    ''' _check_product_line: used for validation: The whole quantity request/input of requisition line 
    can't be greater than the remaining quantity of the Store Requisition line
     (commented but may be used for future need).
    '''

    @api.constrains("master_requisition_line_id", "product_qty")
    def _check_product_line(self):
        for line in self:
            # if line.requisition_type in ('inventory', 'purchase') and line.master_requisition_line_id:
            if line.requisition_type in ('inventory') and line.master_requisition_line_id:
                # actual_remaining = line.master_requisition_line_id.product_qty - sum(line.master_requisition_line_id.requisition_line_ids.filtered(lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory') and l.id != line.id).mapped('product_qty'))
                actual_remaining = line.master_requisition_line_id.product_qty - sum(
                    line.master_requisition_line_id.requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state != 'cancel'
                                  and l.requisition_type in ('inventory') and l.id != line.id).mapped('product_qty'))
                if round(line.product_qty, 5) > round(actual_remaining, 5):
                    raise ValidationError(
                        _(
                            "The whole quantity of requisition line can't be greater than the remaining quantity of the Store Requisition line."
                        )
                    )

    @api.onchange('product_id')
    def onchange_product_id(self):
        for rec in self:
            rec.product_uom_id = rec.product_id.uom_id.id if rec.product_id else False

    @api.depends('move_ids.state', 'move_ids.scrapped', 'move_ids.product_uom_qty', 'move_ids.product_uom',
                 'purchase_line_ids.qty_received', 'requisition_line_ids.received_qty')

    def _compute_qty_delivered(self):
        print('Calculating Received Qty')
        for line in self:
            # TODO: maybe one day, this should be done in SQL for performance sake
            if line.requisition_type == 'use':
                inventory_requisition_line_ids = line.requisition_line_ids.filtered(lambda r: r.requisition_type == 'inventory')
                inventory_requisition_received_qty = sum(l.received_qty for l in inventory_requisition_line_ids)

                direct_received_qty = self._get_transfered_qty(line)

                line.received_qty = inventory_requisition_received_qty + direct_received_qty

            elif line.requisition_type == 'inventory':
                qty = self._get_transfered_qty(line)
                line.received_qty = qty
            elif line.requisition_type == 'purchase':
                line.received_qty = sum(purchase_line.qty_received for purchase_line in line.purchase_line_ids)
            else:
                line.received_qty = 0.0

    def _get_transfered_qty(self, line):
        qty = 0.0
        outgoing_moves, incoming_moves = line._get_outgoing_incoming_moves()
        for move in outgoing_moves:
            if move.state != 'done':
                continue
            qty -= move.product_uom._compute_quantity(move.product_uom_qty, line.product_uom_id,
                                                      rounding_method='HALF-UP')
        for move in incoming_moves:
            if move.state != 'done':
                continue
            qty += move.product_uom._compute_quantity(move.product_uom_qty, line.product_uom_id,
                                                      rounding_method='HALF-UP')
        return qty

    def action_open_quants(self):
        self.ensure_one()
        action = self.product_id.action_open_quants()
        action['name'] = _('Available Quantity')
        action['context'].update({'create': False, 'edit': False})
        return action

    @api.depends('product_qty', 'received_qty')
    def _compute_remaining_qty(self):
        for rec in self:
            rec.remaining_qty = rec.product_qty - rec.received_qty

    def _get_outgoing_incoming_moves(self):
        outgoing_moves = self.env['stock.move']
        incoming_moves = self.env['stock.move']

        moves = self.move_ids.filtered(
            lambda r: r.state != 'cancel' and not r.scrapped and self.product_id == r.product_id)

        for move in moves:

            if move.location_dest_id.warehouse_id.id == self.requisition_id.requesting_warehouse.id:
                incoming_moves |= move
            elif move.location_id.warehouse_id.id == self.requisition_id.requesting_warehouse.id:
                outgoing_moves |= move

        return outgoing_moves, incoming_moves

    @api.model_create_multi
    def create(self, vals):

        result = super(ProductServiceRequisition, self).create(vals)

        for record in result:
            if record.product_id:
                product_name = record.product_id.name
                create_note = u'\u2022' + " Product Added. Name: {}, Requesting Qty: {} ".format(product_name,
                                                                                                 str(record.product_qty))
                record.requisition_id.message_post(body=create_note)

        return result

    def write(self, vals):
        tracking_notes = []
        if vals.get('product_qty'):
            qty_notes = "\t\t" + u'\u2022' + " Requested Quantity Updated for Product {}".format(
                self.product_id.display_name) + "\n" + str(self.product_qty) + u'\u2192' + str(vals['product_qty'])
            tracking_notes += [qty_notes]
        if vals.get('product_id'):
            product_change_notes = "\t\t" + u'\u2022' + " Product Changed" + "\n" + str(
                self.product_id.name) + u'\u2192' + self.env['product.product'].browse(vals['product_id']).name
            tracking_notes += [product_change_notes]

        result = super(ProductServiceRequisition, self).write(vals)
        for note in tracking_notes:
            self.requisition_id.message_post(body=note)

        return result

    def unlink(self):
        for rec in self:
            if rec.requisition_id.state == 'approved':
                if not self.env.user.has_group('misl_requisition.misl_requisition_admin'):
                    raise ValidationError(_("You don't have access to delete the line in approved stage"))

                if rec.requisition_id.requisition_type == 'purchase' and len(rec.purchase_line_ids) > 0:
                    po_name_string = ','.join([po for po in rec.purchase_line_ids.order_id.mapped('name')])
                    raise ValidationError(
                        "The deleted item {} is used in Purchase Orders({}).Delete this item from the mentioned purchase orders first".format(
                            rec.product_id.name, po_name_string))

                if rec.requisition_id.requisition_type == 'inventory' and len(rec.move_ids) > 0:
                    to_name_string = ','.join([to for to in rec.move_ids.picking_id.mapped('name')])
                    raise ValidationError(
                        "The deleted item {} is used in Transfer Orders({}).Delete this item from the mentioned Transfer first".format(
                            rec.product_id.name, to_name_string))

                if rec.requisition_id.requisition_type == 'use':
                    if len(rec.requisition_line_ids) > 0:
                        req_name_string = ','.join(
                            [req for req in rec.requisition_line_ids.requisition_id.mapped('name')])
                        raise ValidationError(
                            "The deleted item {} is used in Other Purchase/Inventory Requisitions({}).Delete this item from the mentioned Requisition first".format(
                                rec.product_id.name, req_name_string))
                    if len(rec.money_requisition_line_ids) > 0:
                        req_name_string = ','.join(
                            [po for po in rec.money_requisition_line_ids.requisition_id.mapped('name')])
                        raise ValidationError(
                            "The deleted item {} is used in Other Money Requisitions({}).Delete this item from the mentioned Requisition first".format(
                                rec.product_id.name, req_name_string))

            delete_note = u'\u2022' + "Product Deleted. Name: {}, Requesting Qty: {} ".format(rec.product_id.name,
                                                                                              str(rec.product_qty))
            rec.requisition_id.message_post(body=delete_note)

        return super(ProductServiceRequisition, self).unlink()

    # @api.depends('received_qty', 'budget_qty')
    # def compute_rem_budget_qty(self):
    #     for rec in self:
    #         if rec.requisition_type == 'use':
    #             rec.rem_budget_qty = rec.budget_requisition_line_id.rem_budget_qty \
    #                 if rec.budget_requisition_line_id else 0
    #         else:
    #             if rec.master_requisition_line_id:
    #                 rec.rem_budget_qty = rec.master_requisition_line_id.budget_requisition_line_id.rem_budget_qty \
    #                     if rec.master_requisition_line_id.budget_requisition_line_id else 0
    #             else:
    #                 rec.rem_budget_qty = 0
