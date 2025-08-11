from odoo import models, fields, api, _


class UpcomingTendersWizard(models.Model):
    _name = 'upcoming.tender.wizard'
    _description = 'Upcoming Tenders'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    ut_line_wizard_ids = fields.One2many(
        'upcoming.tender.line.wizard', 'upcoming_tender_id', string='Upcoming Tender Line Wizard')

    def action_create_upcoming_tender(self):
        ut_lines = []
        for line in self.ut_line_wizard_ids:
            ut_lines.append({
                'company_id': self.company_id.id,
                'name': line.name,
                'bid_package_no': line.bid_package_no,
                'description': line.description,
                'product_id': line.product_id.id,
                'quantity': line.quantity,
                'uom_id': line.uom_id.id,
                'bg_amount': line.bg_amount,
                'source_of_fund': line.source_of_fund,
                'estimated_unit_price': line.estimated_unit_price,
                'tender_list_id': line.tender_list_id.id,
            })

        create_uc_tender_ids = self.env['upcoming.tender'].create(ut_lines)

        return {
            'type': 'ir.actions.act_window',
            'name': 'Upcoming Tender',
            'res_model': 'upcoming.tender',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': [('id', 'in', create_uc_tender_ids.ids)],
            'context': {'create': False}
        }

class UpcomingTendersWizardLine(models.Model):
    _name = 'upcoming.tender.line.wizard'
    _description = 'Floating Tenders Line Wizard'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    upcoming_tender_id = fields.Many2one(
        'upcoming.tender.wizard', string='Upcoming Tender', ondelete='cascade', tracking=True)
    name = fields.Char(string='PE', tracking=True)
    bid_package_no = fields.Char(string='BID Package', tracking=True)
    description = fields.Char(string='Description of Item', tracking=True)
    product_id = fields.Many2one(comodel_name='product.product', string='Product', ondelete='restrict')
    quantity = fields.Float(string='Quantity', tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    bg_amount = fields.Float(string='Bank Guarantee Amount', tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', tracking=True)
    estimated_unit_price = fields.Float(string='Estd. Unit Price (BDT)', tracking=True)
    tender_list_id = fields.Many2one('tender.list', string='Tender List', tracking=True)
