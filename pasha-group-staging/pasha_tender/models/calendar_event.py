from odoo import models, fields, api, _


class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    is_pre_bid_meeting = fields.Boolean(string='Is Pre-Bid Meeting?', tracking=True)
    tender_id = fields.Many2one('tender.floating', string='Tender', tracking=True)
    client_id = fields.Many2one('res.partner', related='tender_id.client_id', string='Client', tracking=True)
    pre_bid_questionnaire = fields.Html(string='Pre-Bid Questionnaire')
    pre_bid_attachment = fields.Binary(string='Attachment')