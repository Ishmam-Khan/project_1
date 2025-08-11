from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import datetime, timedelta
from odoo.exceptions import ValidationError, UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    tender_id = fields.Many2one('tender.floating', string='Tender')
    is_tender_sale = fields.Boolean(string='Is Tender Sale?')
    sale_delivery_schedule_line_ids = fields.One2many('sale.delivery.schedule', 'sale_order_id', string='Delivery Schedule')

    def action_confirm(self):
        res = super().action_confirm()
        for sale_order in self:
            if sale_order.tender_id:
                for line in sale_order.order_line:
                    if line.noa_line_id:
                        awarded_qty = line.noa_line_id.noa_qty

                        sold_qty = line.noa_line_id.sold_qty
                        total_amount = line.noa_line_id.total_amount
                        actual_sold = sold_qty + line.product_uom_qty

                        if actual_sold > awarded_qty:
                            raise UserError(_("You cannot sell more than awarded quantity!"))

                        line.noa_line_id.sudo().write({
                            'sold_qty': actual_sold,
                            'total_amount': total_amount + line.price_subtotal
                        })

        return res


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    tender_id = fields.Many2one('tender.floating', string='Tender')
    noa_line_id = fields.Many2one('noa.line', string='Awarded Line')


class SaleDeliverySchedule(models.Model):
    _name = 'sale.delivery.schedule'
    _description = 'Sale Delivery Schedule'

    sale_order_id = fields.Many2one('sale.order', string='Sale Order')
    percentage = fields.Float(string='Percentage (%)')
    weeks = fields.Float(string='Weeks')
    delivery_date = fields.Date(string='Delivery Date', compute='_compute_delivery_date', store=True)
    extension_weeks = fields.Float(string='Extension Weeks')
    extended_date = fields.Date(string='Extended Date', compute='_compute_extended_date', store=True)

    @api.depends('extension_weeks', 'delivery_date')
    def _compute_extended_date(self):
        for rec in self:
            if rec.delivery_date and rec.extension_weeks:
                rec.extended_date = rec.delivery_date + timedelta(weeks=rec.extension_weeks)
            else:
                rec.extended_date = False

    @api.depends('weeks', 'sale_order_id.tender_id.contract_date', 'sale_order_id.date_order')
    def _compute_delivery_date(self):
        for rec in self:
            if rec.sale_order_id.date_order and rec.weeks and not rec.sale_order_id.tender_id:
                rec.delivery_date = rec.sale_order_id.date_order + timedelta(weeks=rec.weeks)
            elif rec.sale_order_id.tender_id.contract_date and rec.weeks:
                rec.delivery_date = rec.sale_order_id.tender_id.contract_date + timedelta(weeks=rec.weeks)
            else:
                rec.delivery_date = False

    @api.constrains('weeks')
    def _check_weeks(self):
        for rec in self:
            if rec.weeks < 0:
                raise ValidationError(_("Weeks cannot be negative!"))

    @api.constrains('percentage')
    def _check_percentage(self):
        for rec in self:
            if rec.percentage < 0:
                raise ValidationError(_("Percentage cannot be negative!"))
            if rec.percentage > 100:
                raise ValidationError(_("Percentage cannot be greater than 100!"))

