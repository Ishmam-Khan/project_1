from odoo import models, fields

class DeliveryReportYear(models.Model):
    _name = 'delivery.report.year'
    _description = 'Delivery Report Year'
    _order = 'name desc'

    name = fields.Char(string='Year', required=True, size=4)
    date_from = fields.Date(string='Start Date', required=True,
                            help='Start Date, included in the fiscal year.')
    date_to = fields.Date(string='End Date', required=True,
                          help='Ending Date, included in the fiscal year.')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)