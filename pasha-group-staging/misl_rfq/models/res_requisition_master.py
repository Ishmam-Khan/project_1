from datetime import datetime
from num2words import num2words

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class RequisitionMasterExt(models.Model):
    _inherit = "requisition.master"

    rfq_count = fields.Integer(string='RFQ count', default=0, compute='compute_rfq_count')
    po_count = fields.Integer(string='PO count', default=0, compute='_compute_po_count')

    def get_user_department(self):
        for rec in self:
            employee = self.env['hr.employee'].sudo().search([('user_id', '=', rec.employee_id.id)], limit=1)

            # Get department
            if not employee.department_id.name:
                return
            return employee.department_id.name

    def get_total_amount(self):
        self.ensure_one()
        total_amount = sum(self.product_service_money_req_ids.mapped('price_subtotal'))
        return total_amount

    def total_amount_inwords(self):
        self.ensure_one()
        # Convert the number to words using num2words

        amount_in_words = num2words(self.get_total_amount(), lang='en')  # Use 'en_IN' for the Indian numbering system

        # Customize the output based on your requirements
        if self.env.company.currency_id.name == 'BDT':
            amount_in_words = 'BDT ' + amount_in_words.upper() + ' ONLY.'
        elif self.env.company.currency_id.name == 'USD':
            amount_in_words = 'USD ' + amount_in_words.upper() + ' ONLY.'
        # Add more currencies as needed
        return amount_in_words

    def final_approved(self):
        for rec in self:
            final_approved = self.env['approval.history'].search(
                [('action_type', '=', 'final_approval')],
                order='id desc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )
            return final_approved.user_id.name

    def _get_pos_based_on_pr_line_and_product_wise(self, requisition_id=None, product_ids:list=None):
        """ Return a list of unique purchase orders related to this record.
        :param requisition_id: The requisition ID.
        :param product_ids: The list of product IDs.
        :return: A list of unique purchase orders.
        """
        purchase_orders = self.env['purchase.order']
        for rec in self:
            domain = [
                ('company_id', '=', self.env.company.id),
                # ('state', '=', 'done')
            ]
            if requisition_id:
                domain.append(('requisition_id', '=', requisition_id))
            if product_ids:
                domain.append(('product_id', 'in', product_ids))
            else:
                domain.append(('product_id', 'in', rec.product_service_money_req_ids.mapped('product_id').ids))

            po_lines = self.env['purchase.order.line'].search(domain)
            purchase_orders |= po_lines.mapped('order_id')
        return purchase_orders

    @api.depends('product_service_money_req_ids')
    def _compute_po_count(self):
        for rec in self:
            rec.po_count = len(rec._get_pos_based_on_pr_line_and_product_wise(requisition_id=rec.id))

    def get_action_po(self):
        """Open the list of related purchase orders."""
        self.ensure_one()
        purchase_orders = self._get_pos_based_on_pr_line_and_product_wise(requisition_id=self.id)
        return {
            'type': 'ir.actions.act_window',
            'name': 'PO',
            'view_mode': 'list,form',
            'res_model': 'purchase.order',
            'domain': [('id', 'in', purchase_orders.ids)],
            'context': "{'create': False}"
        }

    def action_view_pos(self):
        """Open the list of related purchase orders."""
        self.ensure_one()
        purchase_orders = self._get_pos_based_on_pr_line_and_product_wise()
        action = self.env.ref('purchase.purchase_rfq').read()[0]
        action['domain'] = [('id', 'in', purchase_orders.ids)]
        action['context'] = {'create': False}
        return action

    def generate_rfq_with_multiple_requisition(self):
        """Generate RFQ for multiple or single requisition"""
        if all(requisition_type != 'purchase' for requisition_type in self.mapped('requisition_type')):
            raise ValidationError("RFQ can't generate against Master Requisition.")

        if not all(state == 'approved' for state in self.mapped('state')):
            raise ValidationError(_("You can create RFQ only for Approved Purchase Requisition."))

        # Prepare lines from all requisitions
        pr_lines = []
        for req in self:
            pr_lines.extend([(0, 0, {
                'requisition_id': req.id,
                'requisition_line_id': line.id,
                'product_id': line.product_id.id,
                'product_uom_qty': line.remaining_qty,
                'uom_id': line.product_uom_id.id,
                'unit_price': line.unit_price,
                'price_subtotal': line.remaining_qty * line.unit_price,
                'specification': line.product_id.name,
                'remarks': line.reason,
            }) for line in req.product_service_req_id if line.remaining_qty > 0 and line.payment_type != 'local_purchase'])
        if not pr_lines:
            raise ValidationError(_("RFQ can't generate against Empty Requisition Lines."))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate RFQ Wizard'),
            'res_model': 'purchase.requisition.wizard',
            'target': 'new',
            'view_mode': 'form',
            'context': {
                'default_purchase_requisition_ids': self.ids,
                'default_pr_wizard_line_ids': pr_lines,
            }
        }

    def compute_rfq_count(self):
        for rec in self:
            rec.rfq_count = self.env['request.for.quotation'].search_count(
                [('requisition_master_ids', 'in', self.ids)]
            )

    def action_get_rfq(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'RFQ',
            'view_mode': 'list,form',
            'res_model': 'request.for.quotation',
            'domain': [('requisition_master_ids', 'in', self.ids)],
            'context': "{'create': False}"
        }

    def action_for_generate_po(self):
        """Generate PO From Purchase Requisition."""
        if all(requisition_type != 'purchase' for requisition_type in self.mapped('requisition_type')):
            raise ValidationError("RFQ can't generate against Master Requisition.")

        if not all(state == 'approved' for state in self.mapped('state')):
            raise ValidationError(_("You can create purchase requisitions only for Approved state."))

        po_line = []
        for req in self:
            currency_id = None
            if req.product_service_req_id:
                currency_list = req.product_service_req_id.mapped('purchase_currency_type')
                currency_list_type = all(currency == 'local_purchase' for currency in currency_list)
                currency_id = self.env.company.currency_id.id if currency_list_type else None


            po_line.extend([(0, 0, {
                'requisition_id': req.id,
                'requisition_line_id': line.id,
                'product_id': line.product_id.id,
                'product_qty': line.remaining_qty,
                'product_uom': line.product_uom_id.id,
                'price_unit': line.qo_unit_price if line.qo_unit_price and line.qo_unit_price != 0.0 else line.unit_price,
                'price_subtotal': line.remaining_qty * line.unit_price,
                'payment_type': line.payment_type,
                'qo_partner_id': line.qo_partner_id.id,
                'purchase_currency_type': line.purchase_currency_type,
            }) for line in req.product_service_req_id if line.remaining_qty > 0])
        # purchase_payment_type = self.mapped('purchase_requisition_type')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate PO'),
            'res_model': 'res.purchase.order.wizard',
            'target': 'new',
            'view_mode': 'form',
            'context': {
                'default_purchase_requisition_ids': self.ids,
                "default_currency_id": currency_id,
                "default_po_wizard_line_ids": po_line,
            }
        }


class RequisitionLineExt(models.Model):
    """This mode used for Store Requisition line."""
    _inherit = "requisition.product.service"

    unit_price = fields.Float(string="Unit Price", tracking=True)
    price_subtotal = fields.Float(string="Subtotal")
    payment_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase'),
            ('local_purchase', 'Local Purchase')
        ], string="Payment Type", default='local_purchase')
    last_po_id = fields.Many2one('purchase.order', string='Last PO Ref', ondelete='cascade')
    last_vendor_id = fields.Many2one(
        'res.partner', string='Last Vendor', compute='_get_po_last_vendor_id', store=False)
    cs_ref_id = fields.Many2one('comparative.statement', string=" Last CS")
    po_unit_price = fields.Float(string="Last Unit Price", compute='_get_po_unit_price', store=False)
    po_currency_id = fields.Many2one(
        'res.currency', 'Currency', default=lambda self: self.env.company.currency_id.id)

    qo_quantity = fields.Float(string="CS Qty")
    qo_unit_price = fields.Float(string="CS U.Price")
    qo_price_subtotal = fields.Float(string="CS P.Subtotal")
    qo_partner_id = fields.Many2one(
        'res.partner', string="Selected Vendor", default=lambda self: self.env.company.po_vendor_id.id)
    purchase_currency_type = fields.Selection(
        [
            ('local_purchase', 'Local Purchase'),
            ('foreign_purchase', 'Foreign Purchase')
        ], string="Purchase Currency Types", default="local_purchase"
    )

    @api.onchange('payment_type')
    def _onchange_payment_type(self):
        if self.payment_type == 'local_purchase':
            if not self.env.company.po_vendor_id.id:
                raise ValidationError(_("Please set default vendor for local purchase."))
            self.qo_partner_id = self.env.company.po_vendor_id.id
        else:
            self.qo_partner_id = None

    @api.onchange('product_id')
    def _onchange_product_id_set_currency_type(self):
        for rec in self:
            if rec.product_id and hasattr(rec.product_id, 'item_origin'):
                if rec.product_id.item_origin == 'foreign':
                    rec.purchase_currency_type = 'foreign_purchase'
                elif rec.product_id.item_origin == 'local':
                    rec.purchase_currency_type = 'local_purchase'

    def write(self, vals):
        tracking_notes = []
        if vals.get('unit_price'):
            qty_notes = "\t\t" + u'\u2022' + " Unit Price Changed for Product {}".format(
                self.product_id.display_name) + "\n" + str(self.unit_price) + u'\u2192' + str(vals['unit_price'])
            tracking_notes += [qty_notes]

        if vals.get('price_subtotal'):
            qty_notes = "\t\t" + u'\u2022' + " Price Subtotal Updated for Product {}".format(
                self.product_id.display_name) + "\n" + str(self.price_subtotal) + u'\u2192' + str(vals['price_subtotal'])
            tracking_notes += [qty_notes]

        result = super(RequisitionLineExt, self).write(vals)
        for note in tracking_notes:
            self.requisition_id.message_post(body=note)

        return result

    @api.onchange('product_qty', 'unit_price')
    def _compute_price_subtotal(self):
        for rec in self:
            rec.price_subtotal = rec.product_qty * rec.unit_price

    def _get_last_po_line_obj(self, product_id):
        """This method is used to get last PO line object.
        :param product_id: Product ID
        :return: PO Line Object
        """
        po_obj = self.env['purchase.order.line'].search(
            [
                ('product_id', '=', product_id),
                ('company_id', '=', self.env.company.id),
                ('state', '=', 'done')], order='id desc', limit=1
        )
        return po_obj

    @api.depends('product_id')
    def _get_po_last_vendor_id(self):
        for rec in self:
            po_obj = self._get_last_po_line_obj(rec.product_id.id)
            rec.last_vendor_id = po_obj.order_id.partner_id.id

    @api.onchange('product_id')
    def _get_last_po_id(self):
        for rec in self:
            po_obj = self._get_last_po_line_obj(rec.product_id.id)
            rec.last_po_id = po_obj.order_id.id

    @api.depends('product_id')
    def _get_po_last_cs_id(self):
        """NOTE:: This method is not used anymore."""
        for rec in self:
            po_obj = self._get_last_po_line_obj(rec.product_id.id)
            rec.last_cs_id = po_obj.order_id.comparative_statement_id.id

    @api.depends('product_id')
    def _get_po_unit_price(self):
        for rec in self:
            po_obj = self._get_last_po_line_obj(rec.product_id.id)
            rec.po_unit_price = po_obj.price_unit

    @api.onchange('po_unit_price')
    def _get_po_currency_id(self):
        for rec in self:
            po_obj = self._get_last_po_line_obj(rec.product_id.id)
            rec.po_currency_id = po_obj.order_id.currency_id.id

    @api.onchange('po_unit_price')
    def _get_unit_price(self):
        for rec in self:
            po_obj = self._get_last_po_line_obj(rec.product_id.id)
            rec.unit_price = po_obj.price_unit
