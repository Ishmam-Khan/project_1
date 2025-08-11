from odoo import models, fields, api
from odoo.exceptions import ValidationError


class InheritPurchaseOrder(models.Model):
    _order = 'id desc'
    _inherit = 'purchase.order'

    requisition_master_ids = fields.Many2many('requisition.master', string="Purchase Requisition", store=True)
    custom_requisition_id = fields.Many2one('requisition.master', string="Requisition Reference", ondelete='restrict')

    #coometn-for-upgrade
    # operating_unit_id = fields.Many2one('operating.unit', string="Operating Unit")
    master_requisition_id = fields.Many2one('requisition.master', string='Store Requisition',
                                            related='custom_requisition_id.master_requisition', store=True,
                                            ondelete='restrict')
    is_po_agreement_id = fields.Boolean(compute='compute_po_agreement_id', store=True)
    is_custom_requisition_id = fields.Boolean(compute='compute_is_custom_requisition_id', store=True, default=False)

    @api.depends('custom_requisition_id')
    def compute_is_custom_requisition_id(self):
        for rec in self:
            if rec.custom_requisition_id:
                rec.is_custom_requisition_id = True

    @api.depends('requisition_id')
    def compute_po_agreement_id(self):
        for rec in self:
            if rec.requisition_id:
                rec.is_po_agreement_id = True

    @api.onchange('custom_requisition_id')
    def onchange_custom_requisition_id(self):
        for rec in self:
            if not rec.requisition_id and rec.custom_requisition_id:
                rec.date_order = fields.Datetime.now()
                line_dict_list = []
                for line in rec.custom_requisition_id.product_service_req_id:
                    line_vals = {
                        'product_id': line.product_id.id,
                        'product_qty': line.product_qty,
                        'product_uom': line.product_uom_id.id,
                        'name': line.product_id.display_name,
                        'date_planned': rec.custom_requisition_id.date_required,
                        'custom_requisition_line_id': line.id
                    }
                    line_dict_list.append(line_vals)

                rec.order_line = [(6, 0, [])]

                rec.order_line = [(0, 0, dict_item) for dict_item in line_dict_list]

                #
                # rec.picking_type_id = rec.custom_requisition_id.requester_operating_unit.warehouse_id.in_type_id.id
                # rec.operating_unit_id = rec.custom_requisition_id.requester_operating_unit.id

    @api.onchange('requisition_id')
    def _onchange_requisition_id(self):
        super(InheritPurchaseOrder, self)._onchange_requisition_id()
        if self.requisition_id:
            self.custom_requisition_id = self.requisition_id.custom_requisition_id

            #
            # self.operating_unit_id = self.requisition_id.custom_requisition_id.requester_operating_unit.id

    # comment-for-upgrade
    # @api.onchange('operating_unit_id')
    # def _onchange_operating_unit_id(self):
    #     if self.operating_unit_id:
    #         return {
    #             'domain': {
    #                 'project_receiver_name': [('operating_unit_id', '=', self.operating_unit_id.id)]
    #             }
    #         }
    #     else:
    #         return {
    #             'domain': {
    #                 'project_receiver_name': []
    #             }
    #         }

    # @api.onchange('project_receiver_name')
    # def _onchange_project_receiver_name(self):
    #     if self.project_receiver_name:
    #         self.project_receiver_contact = self.project_receiver_name.work_phone  # Assuming 'work_phone' is the contact field in hr.employee
    #     else:
    #         self.project_receiver_contact = ''


class InheritPurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    custom_requisition_line_id = fields.Many2one('requisition.product.service', string='Requisition Line ID')

    @api.constrains('product_qty', 'custom_requisition_line_id', 'state')
    def _check_order_line(self):
        for record in self:
            if len(record.custom_requisition_line_id) > 0:
                previous_qty = self.env['purchase.order.line'].search(
                    [('custom_requisition_line_id', '=', record.custom_requisition_line_id.id),
                     ('order_id.state', 'in', ('done', 'purchase')), ('id', '!=', record.id)])
                qty_sum = round(sum(i.product_qty for i in previous_qty), 5) + round(record.product_qty, 5)
                if qty_sum > record.custom_requisition_line_id.product_qty:
                    # if record.product_id.product_type == 'service' or record.display_type == 'line_section' or record.display_type == 'line_note':
                    if record.product_id.type == 'service' or record.display_type == 'line_section' or record.display_type == 'line_note':
                        print("----add product----------.")
                    else:
                        raise ValidationError(
                            f"The product quantity for '{record.name}' is exceeding from the purchase requisition.")
            # elif record.product_id.product_type == 'service' or record.display_type == 'line_section' or record.display_type == 'line_note':
            elif record.product_id.type == 'service' or record.display_type == 'line_section' or record.display_type == 'line_note':
                print("----added product-----.")

            else:
                if record.order_id.custom_requisition_id:
                    if not record.product_id in record.order_id.custom_requisition_id.product_service_req_id.mapped(
                            'product_id'):
                        raise ValidationError(
                            f"'{record.name}' is not found in  the purchase requisition.")
