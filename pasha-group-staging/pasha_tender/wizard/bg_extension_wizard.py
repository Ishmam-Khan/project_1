from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class BGExtensionWizard(models.TransientModel):
    _name = 'bg.extension.wizard'
    _description = 'BG Extension Wizard'

    bank_guarantee_id = fields.Many2one('bank.guarantee', string='Bank Guarantee')
    extension_date = fields.Date(string='Extension Date', required=True)
    tender_id = fields.Many2one('tender.floating', string='Tender', related='bank_guarantee_id.tender_id')
    actual_tender_amount = fields.Float(string='BG Amount',
                                        related='bank_guarantee_id.est_total_price')
    no_of_quarters = fields.Integer(string='No of Quarters', required=True, default=1)

    margin_percentage = fields.Float(string='Margin Percentage', default=lambda self: float(
        self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_margin_percentage')))
    commission_percentage = fields.Float(string='Commission Percentage', default=lambda self: float(
        self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_commission_percentage')))
    vat_percentage = fields.Float(string='VAT Percentage', default=lambda self: float(
        self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_vat_percentage')))
    bangladesh_bank_vat_percentage = fields.Float(string='Bangladesh Bank VAT Percentage', default=lambda self: float(
        self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bank_vat_percentage')))

    margin_amount = fields.Float(string='Margin Amount', compute='_compute_extension_amount')
    commission_amount = fields.Float(string='Commission Amount', compute='_compute_extension_amount')
    vat_amount = fields.Float(string='VAT Amount', compute='_compute_extension_amount')
    total_extension_amount = fields.Float(string='Total Extension Amount', compute='_compute_extension_amount')

    extension_reason = fields.Text(string='Extension Reason')

    @api.constrains('no_of_quarters')
    def _check_no_of_quarters(self):
        for record in self:
            if record.no_of_quarters < 1:
                raise ValidationError(_('Number of Quarters must be equal to or greater than 1!'))

    @api.depends('margin_percentage', 'commission_percentage', 'vat_percentage', 'bangladesh_bank_vat_percentage',
                 'no_of_quarters')
    def _compute_extension_amount(self):
        for rec in self:
            if rec.margin_percentage or rec.commission_percentage or rec.vat_percentage or rec.bangladesh_bank_vat_percentage or rec.no_of_quarters:
                rec.margin_amount = ((rec.actual_tender_amount * rec.margin_percentage) / 100) * rec.no_of_quarters
                rec.commission_amount = ((
                                                     rec.actual_tender_amount * rec.commission_percentage) / 100) * rec.no_of_quarters
                bank_vat_amount = (rec.actual_tender_amount * rec.bangladesh_bank_vat_percentage) / 100
                rec.vat_amount = ((bank_vat_amount * rec.vat_percentage) / 100) * rec.no_of_quarters
                rec.total_extension_amount = rec.margin_amount + rec.commission_amount + rec.vat_amount
            else:
                rec.margin_amount = 0.0
                rec.commission_amount = 0.0
                rec.vat_amount = 0.0
                rec.total_extension_amount = 0.0

    @api.model
    def default_get(self, fields_list):
        res = super(BGExtensionWizard, self).default_get(fields_list)
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        bank_guarantee = self.env[active_model].sudo().browse(active_id)
        if bank_guarantee:
            res['bank_guarantee_id'] = bank_guarantee.id

        return res

    def button_confirm_extension(self):
        for rec in self:
            if not rec.extension_reason:
                raise ValidationError(_('Please enter the extension reason!'))

            bg = rec.bank_guarantee_id
            if not bg.margin_debit_account_id or not bg.commission_debit_account_id or not bg.vat_debit_account_id or not bg.journal_id:
                raise ValidationError(_('Please set the debit accounts for margin, commission, and VAT and Journal!'))

            account_move = self.env['account.move'].create({
                'journal_id': bg.journal_id.id,
                'date': rec.extension_date or fields.Date.context_today(self),
                'ref': bg.name,
                'bank_guarantee_id': bg.id,
                'line_ids': [
                    (0, 0, {
                        'account_id': bg.margin_debit_account_id.id,
                        'debit': rec.margin_amount,
                        'credit': 0.0,
                        'name': 'Margin Debit',
                    }),
                    (0, 0, {
                        'account_id': bg.commission_debit_account_id.id,
                        'debit': rec.commission_amount,
                        'credit': 0.0,
                        'name': 'Commission Debit',
                    }),
                    (0, 0, {
                        'account_id': bg.vat_debit_account_id.id,
                        'debit': rec.vat_amount,
                        'credit': 0.0,
                        'name': 'VAT Debit',
                    }),
                    (0, 0, {
                        'account_id': bg.journal_id.default_account_id.id,
                        'debit': 0.0,
                        'credit': rec.total_extension_amount,
                        'name': 'Total Extension Credit',
                    })
                ]
            })
            account_move.sudo().action_post()

            bg.move_ids = [(4, account_move.id)]
            bg.state = 'extended'

            self.env['extension.history'].sudo().create({
                'bank_guarantee_id': bg.id,
                'tender_id': bg.tender_id.id,
                'extension_date': rec.extension_date,
                'extension_amount': rec.total_extension_amount,
                'no_of_quarters': rec.no_of_quarters,
                'extension_margin': rec.margin_percentage,
                'extension_commission': rec.commission_percentage,
                'extension_vat': rec.vat_percentage,
                'extension_margin_amount': rec.margin_amount,
                'extension_commission_amount': rec.commission_amount,
                'extension_vat_amount': rec.vat_amount,
                'extension_reason': rec.extension_reason,
            })

