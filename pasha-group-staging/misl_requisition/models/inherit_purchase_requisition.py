import datetime

from odoo import models, fields, api


class InheritPurchaseRequisition(models.Model):
    _order = 'id desc'
    _inherit = 'purchase.requisition'

    custom_requisition_id = fields.Many2one('requisition.master', string="Purchase Requisition", ondelete='restrict')
    #
    #operating_unit_id = fields.Many2one('operating.unit', string="Operating Unit")
    master_requisition_id = fields.Many2one('requisition.master', string='Store Requisition',
                                            related='custom_requisition_id.master_requisition')
    is_join_venture = fields.Boolean('Is Join Venture')
    join_venture_id = fields.Many2one('res.company', string='Join Venture',
                                      domain=[('company_type', '=', 'joint_venture')])
    # terms_condition_id = fields.Many2one('terms.condition', string='Terms and Conditions',
    #                                      compute='_select_quotations_terms_condition_id')


    # comment-for-upgrade

    # @api.depends('join_venture_id')
    # def _select_quotations_terms_condition_id(self):
    #     for record in self:
    #         if record.join_venture_id:
    #             record.terms_condition_id = self.env['terms.condition'].search(
    #                 [('company_id', '=', record.join_venture_id.id)], limit=1).id
    #         else:
    #             record.terms_condition_id = False

    # @api.onchange('is_join_venture')
    # def update_is_join_venture(self):
    #     for order in self:
    #         if self.is_join_venture == False:
    #             termsandcondition_data = self.env['terms.condition'].search(
    #                 [('company_id.id', '=', order.company_id.id)])
    #             notes = ""
    #             for record in termsandcondition_data:
    #                 notes += record.terms_condition + "\n"  # Adjust this according to your actual field name
    #             order.description = notes

    # @api.onchange('join_venture_id', 'company_id')
    # def update_quotations_terms_and_condition(self):
    #     for order in self:
    #         if order.is_join_venture and order.join_venture_id:
    #
    #             termsandcondition_data = self.env['terms.condition'].search(
    #                 [('company_id.id', '=', order.join_venture_id.id)])
    #             # Fetching data from termsandcondition table based on the common key
    #         else:
    #             termsandcondition_data = self.env['terms.condition'].search(
    #                 [('company_id.id', '=', order.company_id.id)])
    #
    #         notes = ""
    #         for record in termsandcondition_data:
    #             notes += record.terms_condition + "\n"  # Adjust this according to your actual field name
    #         order.description = notes

    @api.onchange('custom_requisition_id')
    def onchange_custom_requisition_id(self):
        for rec in self:

            if rec.custom_requisition_id:
                # noinspection PyUnresolvedReferences
                rec.date_end = rec.custom_requisition_id.date_required
                rec.ordering_date = datetime.date.today()
                rec.schedule_date = rec.custom_requisition_id.date_required
                rec.company_id = rec.company_id

                line_dict_list = []
                for line in rec.custom_requisition_id.product_service_req_id:
                    line_vals = {
                        'product_id': line.product_id.id,
                        'product_qty': line.product_qty - line.received_qty,
                        'product_uom_id': line.product_uom_id.id,
                        'schedule_date': rec.custom_requisition_id.date_required,
                        'custom_requisition_line_id': line.id,
                        # 'purchase_order_qty': line.product_qty,
                    }
                    line_dict_list.append(line_vals)
                rec.line_ids = [(6, 0, [])]
                rec.line_ids = [(0, 0, dict_item) for dict_item in line_dict_list]

                # rec.warehouse_id = rec.custom_requisition_id.requester_operating_unit.warehouse_id.id
                # rec.picking_type_id = rec.custom_requisition_id.requester_operating_unit.warehouse_id.in_type_id.id
                # rec.operating_unit_id = rec.custom_requisition_id.requester_operating_unit.id

                rec.warehouse_id = rec.custom_requisition_id.requesting_warehouse.id
                rec.picking_type_id = rec.custom_requisition_id.requesting_warehouse.in_type_id.id
                #
                #rec.operating_unit_id = rec.custom_requisition_id.requester_operating_unit.id

                rec.operating_unit_i
                if rec.custom_requisition_id.master_requisition:
                    rec.origin = rec.custom_requisition_id.master_requisition.name
                else:
                    rec.origin = rec.custom_requisition_id.name

            else:
                rec.custom_requisition_id = False
                rec.date_end = None
                rec.ordering_date = False
                rec.origin = False
                rec.schedule_date = False
                rec.line_ids = [(6, 0, [])]
                rec.warehouse_id = False
                # rec.picking_type_id = False
                #
                #rec.operating_unit_id = False


class InheritPurchaseRequisitionLine(models.Model):
    _inherit = 'purchase.requisition.line'

    custom_requisition_line_id = fields.Many2one('requisition.product.service', string='Requisition Line ID')
