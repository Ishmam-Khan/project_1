from odoo import models, fields, api, _


class ComingTenders(models.Model):
    _name = 'upcoming.tender'
    _description = 'UpComing Tenders'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='PE', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    bid_package_no = fields.Char(string='BID Package', tracking=True)
    submission_datetime = fields.Datetime(string='Submission Date & Time', tracking=True)
    description = fields.Char(string='Description of Item', tracking=True)
    product_id = fields.Many2one(comodel_name='product.product', string='Product', ondelete='restrict')
    quantity = fields.Float(string='Quantity', tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    bg_amount = fields.Float(string='Bank Guarantee Amount', tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', tracking=True)
    estimated_unit_price = fields.Float(string='Estd. Unit Price (BDT)', tracking=True)
    estimated_total_price = fields.Float(string='Estimated Total Price (BDT)', tracking=True)
    pre_bid_meeting_datetime = fields.Datetime(string='Pre-bid Meeting Date & Time', tracking=True)
    tender_list_id = fields.Many2one('tender.list', string='Tender List', tracking=True)
    floating_tender_ids = fields.One2many('tender.floating', 'upcoming_tender_id', string='Floating Tenders')

    def action_view_tender_floating(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Floating Tenders',
            'res_model': 'tender.floating',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': [('upcoming_tender_id', '=', self.id)],
            'context': {
                'create': False,
            }
        }

    def action_create_floating_tender(self):
        tender_line_ids = [(0, 0, {
            'product_id': self.product_id.id,
            'description': self.description,
            'quantity': self.quantity,
            'uom_id': self.uom_id.id,
            'estimated_unit_cost': self.estimated_unit_price,
            'estimated_total_cost': self.estimated_total_price,
        })]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tender Floating',
            'res_model': 'tender.floating',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_upcoming_tender_id': self.id,
                'default_pe_name': self.name,
                'default_company_id': self.company_id.id,
                'default_bid_package_no': self.bid_package_no,
                'default_submission_datetime': self.submission_datetime,
                'default_source_of_fund': self.source_of_fund,
                'default_bg_amount': self.bg_amount,
                'default_tender_line_ids': tender_line_ids,
            }
        }