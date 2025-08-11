from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime


class PerformanceGuarantee(models.Model):
    _name = 'performance.guarantee'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Performance Guarantee'
    _order = 'id desc'

    name = fields.Char('Name', default="New", required=True)
    date = fields.Date(string='Date', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    user_id = fields.Many2one(
        'res.users', string='Created By', default=lambda self: self.env.user, tracking=True)
    tender_id = fields.Many2one('tender.floating', required=True)
    pe_name = fields.Char(related='tender_id.pe_name')
    bank_id = fields.Many2one('res.bank', string='Bank Name')
    expiry_date = fields.Date('Expiry Date')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('submit', 'Submitted'),
        ('extended', 'Extended'),
        ('released', 'Released'),
        ('expired', 'Expired'),
        ('cancel', 'Cancel')
    ],
        default='draft',
        string='State',
        tracking=True
    )
    tender_total_price = fields.Float(string='Performance Guarantee Amount', tracking=True,
                                      related='tender_id.pg_amount', store=True)
    margin_percentage = fields.Float(
        string='Margin Percentage', tracking=True,
        default=lambda self: float(
            self.env['ir.config_parameter'].sudo().get_param('pasha_tender.pg_margin_percentage')))
    margin_amount = fields.Float(string='Margin Amount', tracking=True, compute='_compute_margin_amount', store=True)
    commission_percentage = fields.Float(string='Commission Percentage', tracking=True,
                                         default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
                                             'pasha_tender.pg_commission_percentage')))
    commission_amount = fields.Float(string='Commission Amount', tracking=True, compute='_compute_margin_amount',
                                     store=True)
    vat_percentage = fields.Float(string='VAT Percentage', tracking=True,
                                  default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
                                      'pasha_tender.pg_vat_percentage')))
    vat_amount = fields.Float(string='VAT Amount', tracking=True, compute='_compute_margin_amount', store=True)
    bangladesh_bank_vat_percentage = fields.Float(string='Bangladesh Bank VAT Percentage', tracking=True,
                                                  default=lambda self: float(
                                                      self.env['ir.config_parameter'].sudo().get_param(
                                                          'pasha_tender.bank_vat_percentage')))
    journal_id = fields.Many2one('account.journal', string='Journal')
    margin_debit_account_id = fields.Many2one('account.account', string='Margin Account')
    commission_debit_account_id = fields.Many2one('account.account', string='Commission Account',
                                                  domain="[('account_type', '=', 'expense')]")
    vat_debit_account_id = fields.Many2one('account.account', string='VAT Account',
                                           domain="[('account_type', '=', 'expense')]")
    no_of_quarters = fields.Integer(string='Number of Quarters', default=1)
    total_performance_guarantee_amount = fields.Float(string='Total Performance Guarantee Amount',
                                                      compute='_compute_total_amount', store=True)
    move_ids = fields.One2many('account.move', 'performance_guarantee_id', string='Account Moves')
    move_count = fields.Integer(string='Move Count', compute='_compute_move_count', store=True)
    pg_extension_line_ids = fields.One2many('pg.extension.history', 'performance_guarantee_id',
                                            string='Extension History')
    total_margin_amount = fields.Float(string='Total Margin Amount', compute='_compute_total_margin_amount')
    requisition_date = fields.Date(string='Requisition Date', tracking=True, default=fields.Date.context_today)
    pg_issue_date = fields.Date(string='PG Issue Date', tracking=True)

    @api.depends('pg_extension_line_ids.extension_margin_amount', 'margin_amount')
    def _compute_total_margin_amount(self):
        for record in self:
            extension_margin_amount = sum(
                record.pg_extension_line_ids.mapped('extension_margin_amount')) if record.pg_extension_line_ids else 0
            main_margin = record.margin_amount
            if extension_margin_amount or main_margin:
                record.total_margin_amount = extension_margin_amount + main_margin
            else:
                record.total_margin_amount = 0

    def button_release_pg(self):
        self.ensure_one()
        if not self.margin_debit_account_id or not self.journal_id:
            raise ValidationError(_('Please set the debit accounts for margin, commission, and VAT and Journal!'))

        account_move = self.env['account.move'].create([{
            'journal_id': self.journal_id.id,
            'date': self.date or fields.Date.context_today(self),
            'ref': self.name,
            'performance_guarantee_id': self.id,
            'line_ids': [
                (0, 0, {
                    'name': 'Released Bank Guarantee Margin',
                    'account_id': self.margin_debit_account_id.id,
                    'debit': 0,
                    'credit': self.total_margin_amount,
                }),
                (0, 0, {
                    'name': 'Released Bank Guarantee',
                    'account_id': self.journal_id.default_account_id.id,
                    'debit': self.total_margin_amount,
                    'credit': 0,
                }),
            ],
        }])

        account_move.sudo().action_post()
        self.write({'state': 'released', 'move_ids': [(4, account_move.id)]})

    @api.constrains('no_of_quarters')
    def _check_no_of_quarters(self):
        for record in self:
            if record.no_of_quarters < 1:
                raise ValidationError(_('Number of Quarters must be equal to or greater than 1!'))

    @api.depends('move_ids')
    def _compute_move_count(self):
        for record in self:
            if record.move_ids:
                record.move_count = len(record.move_ids)
            else:
                record.move_count = 0

    def action_view_account_moves(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Account Moves',
            'view_mode': 'list,form',
            'res_model': 'account.move',
            'domain': [('performance_guarantee_id', '=', self.id)],
            'context': {'create': False, 'delete': False}
        }

    @api.depends('tender_total_price', 'margin_percentage', 'commission_percentage', 'vat_percentage',
                 'bangladesh_bank_vat_percentage', 'no_of_quarters')
    def _compute_margin_amount(self):
        for rec in self:
            if rec.tender_total_price or rec.margin_percentage or rec.commission_percentage or rec.vat_percentage or rec.bangladesh_bank_vat_percentage or rec.no_of_quarters:
                rec.margin_amount = ((rec.tender_total_price * rec.margin_percentage) / 100) * rec.no_of_quarters
                rec.commission_amount = ((
                                                     rec.tender_total_price * rec.commission_percentage) / 100) * rec.no_of_quarters
                bank_vat_amount = (rec.tender_total_price * rec.bangladesh_bank_vat_percentage) / 100
                rec.vat_amount = ((bank_vat_amount * rec.vat_percentage) / 100) * rec.no_of_quarters
            else:
                rec.margin_amount = 0.0
                rec.commission_amount = 0.0
                rec.vat_amount = 0.0

    @api.depends('margin_amount', 'commission_amount', 'vat_amount')
    def _compute_total_amount(self):
        for rec in self:
            if rec.margin_amount or rec.commission_amount or rec.vat_amount:
                rec.total_performance_guarantee_amount = rec.margin_amount + rec.commission_amount + rec.vat_amount
            else:
                rec.total_performance_guarantee_amount = 0.0

    def action_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'confirm'

    def action_submit_performance_guarantee(self):
        self.ensure_one()
        if not self.margin_debit_account_id or not self.commission_debit_account_id or not self.vat_debit_account_id or not self.journal_id:
            raise ValidationError(_('Please set the debit accounts for margin, commission, and VAT and Journal!'))

        account_move = self.env['account.move'].create([{
            'journal_id': self.journal_id.id,
            'date': self.date or fields.Date.context_today(self),
            'ref': self.name,
            'performance_guarantee_id': self.id,
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {
                    'account_id': self.margin_debit_account_id.id,
                    'debit': self.margin_amount,
                    'credit': 0.0,
                    'name': 'Margin Debit',
                }),
                (0, 0, {
                    'account_id': self.commission_debit_account_id.id,
                    'debit': self.commission_amount,
                    'credit': 0.0,
                    'name': 'Commission Debit',
                }),
                (0, 0, {
                    'account_id': self.vat_debit_account_id.id,
                    'debit': self.vat_amount,
                    'credit': 0.0,
                    'name': 'VAT Debit',
                }),
                (0, 0, {
                    'account_id': self.journal_id.default_account_id.id,
                    'debit': 0.0,
                    'credit': self.total_performance_guarantee_amount,
                    'name': 'Account Credit',
                })
            ]
        }])
        account_move.sudo().action_post()

        self.state = 'submit'
        self.write({'move_ids': [(4, account_move.id)]})

    def action_cancel(self):
        for rec in self:
            rec.state = 'cancel'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                vals['name'] = self.env['ir.sequence'].next_by_code('performance.guarantee', requested_date) or '/'
        return super(PerformanceGuarantee, self).create(vals_list)

    def action_open_extension_wizard(self):
        self.ensure_one()
        return {
            'name': _('Extend PG'),
            'type': 'ir.actions.act_window',
            'res_model': 'pg.extension.wizard',
            'view_mode': 'form',
            'view_type': 'form',
            'view_id': self.env.ref('pasha_tender.pg_extension_view').id,
            'target': 'new',
            'context': {
                'default_performance_guarantee_id': self.id,
            },
        }


class PGExtensionHistory(models.Model):
    _name = 'pg.extension.history'
    _description = 'Extension History'

    performance_guarantee_id = fields.Many2one('performance.guarantee', string='Performance Guarantee')
    tender_id = fields.Many2one('tender.floating', string='Tender', related='performance_guarantee_id.tender_id',
                                store=True)
    actual_tender_amount = fields.Float(string='Performance Guarantee Amount', related='tender_id.pg_amount',
                                        store=True)
    extension_date = fields.Date(string='PG Extension Date', required=True)
    extension_amount = fields.Float(string='PG Extension Amount', required=True)
    no_of_quarters = fields.Integer(string='No of Quarters', required=True, default=1)
    extension_reason = fields.Text(string='PG Extension Reason')
    extension_margin = fields.Float(string='PG Extension Margin (%)')
    extension_commission = fields.Float(string='PG Extension Commission (%)')
    extension_vat = fields.Float(string='PG Extension VAT (%)')
    extension_margin_amount = fields.Float(string='PG Extension Margin Amount')
    extension_commission_amount = fields.Float(string='PG Extension Commission Amount')
    extension_vat_amount = fields.Float(string='PG Extension VAT Amount')
