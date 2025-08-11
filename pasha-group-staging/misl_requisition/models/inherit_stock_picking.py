from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    custom_requisition_id = fields.Many2one('requisition.master', 'Requisition ', copy=False, ondelete='restrict')
    is_internal = fields.Boolean(default=False)
    requisition_type = fields.Selection(
        related='custom_requisition_id.requisition_type',
        string="Requisition Type",
        store=True
    )
    challan_ref = fields.Char("Challan Ref")
    delivery_vechicle = fields.Char("Delivery Vehicle")
    driver_name = fields.Char("Driver Name")
    phone = fields.Char("Phone Number")
    creator_id = fields.Many2one('res.users', string='Created By', readonly=True, default=lambda self: self.env.user)
    create_time = fields.Datetime(
        string='Created Time',
        readonly=True,
        default=fields.Datetime.now
    )
    confirmed_by_id = fields.Many2one('res.users', string='Confirmed By', readonly=True)
    confirmed_time = fields.Datetime(
        string='Confirmed Time',
        readonly=True
    )
    approved_by_id = fields.Many2one('res.users', string='Passed By', readonly=True, compute='_compute_approved_by_id',
                                     store=True)
    approved_time = fields.Datetime(
        string='Approved Time',
        readonly=True
    )
    received_by_id = fields.Many2one('res.users', string='Received By', readonly=True)
    received_time = fields.Datetime(
        string='Received Time',
        readonly=True
    )
    approval_history_ids = fields.One2many('approval.history', 'requisition_id', string='Approval History',
                                           readonly=True)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        cr_id = self.env.context.get('default_custom_requisition_id')
        if cr_id and 'location_dest_id' in fields_list:
            cr = self.env['requisition.master'].browse(cr_id)
            res['location_dest_id'] = cr.location_id.id
        return res

    # if internal transfer from requisition, then user will choose the source location
    @api.depends('picking_type_id', 'partner_id')
    def _compute_location_id(self):
        if self.is_internal:
            return None
        else:
            return super(StockPicking, self)._compute_location_id()


    def _create_approval_history(self, action_type, from_stage, to_stage):
        for record in self:
            # Ensure a user is present (e.g., the user performing the action)
            user = self.env.user
            self.env['approval_history_ids'].create({
                'date': fields.Datetime.now(),
                'from_stage': False,
                'to_stage': False,
                'user_id': user.id,
                'action_type': action_type,
                'requisition_id': record.custom_requisition_id.id if record.custom_requisition_id else False,
            })

    # noinspection PyUnresolvedReferences
    @api.onchange('custom_requisition_id')
    def onchange_requisition_id(self):
        for rec in self:
            if rec.custom_requisition_id:
                requisition = rec.custom_requisition_id
                # rec.picking_type_id = requisition.requester_operating_unit.warehouse_id.int_type_id.id

                # rec.picking_type_id = requisition.warehouse_id.int_type_id.id
                rec.origin = requisition.name
                rec.is_internal = True if requisition.requisition_type in ('use', 'inventory') else False

                # rec.location_dest_id = requisition.requester_operating_unit.warehouse_id.int_type_id.default_location_dest_id.id
                # rec.location_dest_id = requisition.warehouse_id.int_type_id.default_location_dest_id.id

                rec.location_dest_id = requisition.location_id.id

                # comment-for-update ????(need to update below code:)
                # rec.dest_operating_unit_id = requisition.requester_operating_unit.id
                # rec.dest_operating_unit_id = requisition.id

                stock_moves = []
                for prod_line in requisition.product_service_req_id:
                    line_vals = {
                        'product_id': prod_line.product_id.id,
                        'product_uom_qty': prod_line.product_qty - prod_line.received_qty,
                        'product_uom': prod_line.product_uom_id.id,
                        'date': requisition.date_required,
                        'name': prod_line.product_id.name,
                        'company_id': requisition.company_id,
                        # 'location_id': requisition.requester_operating_unit.warehouse_id.int_type_id.default_location_src_id.id,

                        'location_id': requisition.warehouse_id.int_type_id.default_location_src_id.id,
                        # 'location_dest_id': requisition.requester_operating_unit.warehouse_id.int_type_id.default_location_dest_id.id,

                        'location_dest_id': requisition.warehouse_id.int_type_id.default_location_dest_id.id,
                        'requisition_line_id': prod_line.id
                    }
                    stock_moves.append(line_vals)

                rec.move_ids_without_package = [(6, 0, [])]
                rec.move_ids_without_package = [(0, 0, dict_item) for dict_item in stock_moves]

            else:
                rec.custom_requisition_id = False
                rec.move_ids_without_package = [(6, 0, [])]
                # rec.picking_type_id = False
                rec.origin = None
                rec.location_dest_id = False
                rec.location_id = False

    def action_confirm(self):
        # Call the original confirm method
        res = super(StockPicking, self).action_confirm()

        # for picking in self:
        #     product_quantity_map = {}
        #
        #     # Step 1: Collect all requisition lines across move lines
        #     # requisition_lines = picking.move_ids_without_package.mapped('requisition_line_id').filtered(lambda l: l)
        #     if picking.requisition_type in ('use', 'inventory'):
        #         requisition_lines = picking.move_ids_without_package.picking_id.custom_requisition_id.product_service_req_id
        #     else:
        #         requisition_lines = False
        #     # Step 2: Sum total requested quantity per product
        #     for line in requisition_lines:
        #         product = line.product_id
        #         product_quantity_map[product] = (product_quantity_map.get(product, 0.0)
        #                                          + sum(line.filtered(lambda l: l.product_id and l.requisition_type in
        #                                                                        ('use', 'inventory')).mapped('product_qty')))
        #
        #     # Step 3: Validate each move line against total requested quantity
        #     for move in picking.move_ids_without_package:
        #         product = move.product_id
        #         requested_qty = product_quantity_map.get(product, 0.0)
        #         if move.product_uom_qty > requested_qty:
        #             raise ValidationError(_(
        #                 "Transfer quantity ({:.2f}) for product '{}' cannot exceed the total Requisition Quantity ({:.2f})."
        #             ).format(move.product_uom_qty, product.display_name, requested_qty))

        return res

    # @api.constrains('move_ids_without_package')
    # def _check_transfer_quantity_vs_requisition(self):
    #     for picking in self:
    #         for move in picking.move_ids_without_package:
    #             requisition_line = move.requisition_line_id
    #             if requisition_line and move.product_uom_qty > requisition_line.product_qty:
    #                 raise ValidationError(
    #                     _("Transfer quantity ({:.2f}) for product '{}' cannot exceed the Requisition Quantity ({:.2f}).").format(
    #                         move.product_uom_qty,
    #                         move.product_id.display_name,
    #                         requisition_line.product_qty
    #                     )
    #                 )

    # def button_approve_source_destination(self):
    #     # Custom method for source-destination approval
    #     if not self.confirmed_by_id:
    #         # raise UserError('The transfer must be confirmed before approval.')
    #         pass
    #     self.approved_by_id = self.env.user

    def button_validate(self):
        # Custom method for receiving the transfer
        # if not self.approved_by_id:
        # raise UserError('The transfer must be approved before receiving.')
        # pass
        res = super(StockPicking, self).button_validate()
        self.received_by_id = self.env.user
        self.received_time = fields.Datetime.now()
        # p = self._create_approval_history('approval','confirmed_by','approval')

        # received_qty update in Store requisition from Stock Move
        for picking in self:
            if picking.picking_type_id.code == 'incoming':
                total_po_qty = 0
                for move in picking.move_ids:
                    po_line = move.purchase_line_id
                    if po_line and po_line.order_id.requisition_master_ids:

                        for requisition in po_line.order_id.requisition_master_ids:
                            for req_line in requisition.product_service_req_id:
                                if req_line.product_id == po_line.product_id:
                                    req_line.received_qty = sum(
                                        pl.qty_received
                                        # for pl in req_line.purchase_line_ids
                                        for pl in po_line
                                        if pl.order_id.state in ('purchase', 'done')
                                    )

                                    req_line.purchase_order_qty = sum(
                                        pn.product_qty
                                        for pn in po_line
                                        if pn.order_id.state in ('purchase', 'done')
                                    )
        # received_qty update in Store requisition from Stock Move(ends)
        return res

    @api.depends('custom_requisition_id.approval_history_ids')
    def _compute_approved_by_id(self):
        for record in self:
            if record.custom_requisition_id and record.custom_requisition_id.approval_history_ids:
                # Assuming the last approval in the history should be used
                record.approved_by_id = record.custom_requisition_id.approval_history_ids[-1].user_id
                record.approved_time = fields.Datetime.now()
            else:
                record.approved_by_id = False

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        if res.get('is_internal'):
            res['picking_type_id'] = self.env['stock.picking.type'].search(
                [('code', '=', 'internal'), ('company_id', '=', self.env.company.id)], limit=1).id
        return res
