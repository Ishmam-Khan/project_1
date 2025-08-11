from odoo import models, fields, api, _


class AllTenders(models.Model):
    _name = 'all.tenders'
    _description = 'All Tenders'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Name', default='New')
    pe_name = fields.Char(string='PE', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('cancel', 'Cancel'),
        ('close', 'Close')
    ], default='draft', tracking=True, string='Status')
    bid_package_no = fields.Char(string='BID Package', tracking=True)
    sub_package_no = fields.Char(string='Sub package No', tracking=True)
    procurement_method = fields.Selection([
        ('nct', 'National Competitive Tender'),
        ('ict', 'International Competitive Tender'),
    ], string='Procurement Method', default='nct', tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', tracking=True)
    tender_opening_date = fields.Date(string='Tender Opening Date')
    approximate_tender_opening_date = fields.Date(string='Approximate Tender Opening date')
    line_ids = fields.One2many('all.tender.line', 'all_tender_id', string='Tender Lines')
    tender_floating_ids = fields.One2many('tender.floating', 'all_tenders_id', string='Tender Floating')
    tender_opening_line_ids = fields.One2many('tender.opening.line', 'all_tenders_id', string='Tender Opening Lines')
    floating_status = fields.Selection([
        ('floated', 'Floated'),
        ('not_floated', 'Not Floated')
    ], tracking=True, string='Floating Status', compute='_compute_floating_status', store=True)

    @api.depends('tender_floating_ids')
    def _compute_floating_status(self):
        for rec in self:
            if rec.tender_floating_ids:
                rec.floating_status = 'floated'
            else:
                rec.floating_status = 'not_floated'

    def create_tender_floating(self):
        for record in self:
            line_ids = [(0, 0, {
                'product_id': line.product_id.id,
                'description': line.description,
                'quantity': line.quantity,
                'uom_id': line.uom_id.id,
            }) for line in record.line_ids]

            return {
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'tender.floating',
                'target': 'current',
                'context': {
                    'default_all_tenders_id': self.id,
                    'default_pe_name': record.pe_name,
                    'default_bid_package_no': record.bid_package_no,
                    'default_sub_package_no': record.sub_package_no,
                    'default_procurement_type': record.procurement_method,
                    'default_source_of_fund': record.source_of_fund,
                    'default_tender_line_ids': line_ids,
                }
            }

    def action_view_tender_floating(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tender Floating',
            'res_model': 'tender.floating',
            'view_mode': 'list,form',
            'domain': [('all_tenders_id', '=', self.id)],
            'context': {'create': False, 'delete': False}
        }

    def action_cancel(self):
        for record in self:
            record.state = 'cancel'

    def action_confirm(self):
        for record in self:
            record.state = 'confirmed'

    def action_close(self):
        for record in self:
            record.state = 'close'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(self._name) or _("New")
        return super(AllTenders, self).create(vals_list)


class AllTenderLine(models.Model):
    _name = 'all.tender.line'
    _description = 'All Tenders'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    all_tender_id = fields.Many2one('all.tenders', string='Tender', ondelete='cascade')
    product_id = fields.Many2one(
        comodel_name='product.product', string='Product', required=True, ondelete='restrict', tracking=True
    )
    description = fields.Text(string='Description of Goods')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    quantity = fields.Float(string='Qty', tracking=True)
    estimated_unit_cost = fields.Float(string='Estd. Cost in BDT', tracking=True)
    remarks = fields.Text(string='Remarks')