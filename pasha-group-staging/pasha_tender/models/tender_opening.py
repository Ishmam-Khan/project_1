from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class TenderOpening(models.Model):
    _name = 'tender.opening'
    _description = 'Tender Opening'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Name', default='New')
    tender_id = fields.Many2one('tender.floating', string='Tender')
    pe_name = fields.Char(related='tender_id.pe_name', store=True)
    opening_date = fields.Date(string='Opening Date')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    create_by = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user)
    tender_opening_line_ids = fields.One2many('tender.opening.line', 'tender_opening_id', string='Tender Opening Lines')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('closed', 'Closed')
    ],
        default='draft',
        string='Status',
        tracking=True
    )
    estimated_total_cost_price = fields.Float(
        string='Estimated Cost Total Price',
        related='tender_id.estimated_total_cost_price',
        store=True, tracking=True
    )
    actual_est_total_price = fields.Float(
        string='Actual Estimated Total Price',
        related='tender_id.actual_est_total_price',
        store=True, tracking=True
    )
    total_quantity = fields.Float(
        string='Total Quantity',
        related='tender_id.total_quantity',
        store=True, tracking=True
    )
    # contract_number = fields.Char(string='Contract Number')
    # contract_price = fields.Float(string='Contract Price')
    # contract_document = fields.Binary(string='Contract Document')
    # contract_date = fields.Date(string='Contract Date')
    # is_cron_send_mail = fields.Boolean(string='Is Cron Send Mail', default=False)

    # @api.model
    # def contact_mail_send(self):


    def action_view_tender(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tender',
            'res_model': 'tender.floating',
            'view_mode': 'list,form',
            'domain': [('tender_opening_ids', 'in', self.ids)],
            'context': {'create': False, 'delete': False}
        }

    def action_confirmed(self):
        for rec in self:
            rec.state = 'confirmed'

    def action_close(self):
        for rec in self:
            rec.state = 'closed'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(self._name) or _("New")
        return super(TenderOpening, self).create(vals_list)


class TenderOpeningLine(models.Model):
    _name = 'tender.opening.line'
    _description = 'Tender Opening Line'

    all_tenders_id = fields.Many2one('all.tenders', string='All APP')
    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening')
    bidder_id = fields.Many2one('res.partner', string='Bidder')
    quoted_price = fields.Float(string='Quoted Price')
    unit_price = fields.Float(string='Unit Price')
    total_evaluated_loss_capital_price = fields.Float(string='Total Evaluated Loss Capital Price')
    estimated_amount = fields.Float(string='Estimated Amount')
    difference = fields.Float(string='Difference in %(+/-)')
    status_decision = fields.Selection([
        ('qualified', 'Qualified'),
        ('disqualified', 'Disqualified')
    ], string='Status Decision')
    remarks = fields.Text(string='Remarks')

    @api.onchange('quoted_price', 'estimated_amount', 'tender_opening_id.total_quantity')
    def _onchange_quoted_price(self):
        try:
            for rec in self:
                if rec.tender_opening_id.total_quantity and rec.tender_opening_id.total_quantity != 0:
                    rec.unit_price = rec.quoted_price / rec.tender_opening_id.total_quantity
                else:
                    rec.unit_price = 0.0

                if rec.estimated_amount and rec.estimated_amount != 0:
                    rec.difference = ((rec.quoted_price - rec.estimated_amount) / rec.estimated_amount) * 100
                else:
                    rec.difference = 0.0
        except ZeroDivisionError as e:
            raise ValidationError(f"Total Quantity cannot be zero. {e}")



