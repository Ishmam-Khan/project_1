from datetime import datetime

from odoo import models, fields, api, _


class PrebidMeeting(models.Model):
    _name = 'prebid.meeting'
    _description = 'Pre-Bid Meeting Information'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name', default="New", required=True)
    tender_id = fields.Many2one('tender.floating', string='Tender Reference', required=True)
    company_id = fields.Many2one('res.partner', string='Company Name')
    user_id = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user,
                              tracking=True)
    meeting_date = fields.Date('Date')
    meeting_time = fields.Float('Time')
    place = fields.Char('Place')
    agenda = fields.Text('Agenda')
    host_id = fields.Many2one('res.users', string='Meeting Host', default=lambda self: self.env.user)
    guest_ids = fields.Many2many('res.partner', string='Meeting Guests')
    questionnaire = fields.Html('Pre-bid Questionnaire')
    attachment_ids = fields.Many2many('ir.attachment', string='Attachments')
    is_required = fields.Boolean('Meeting Required', default=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('cancel', 'Cancel')],
        default='draft',
        string='State',
        tracking=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
                vals['name'] = new_seq
        return super(PrebidMeeting, self).create(vals_list)

    def action_done(self):
        self.write({'state': 'approved'})

    def action_cancel(self):
        self.write({'state': 'cancel'})