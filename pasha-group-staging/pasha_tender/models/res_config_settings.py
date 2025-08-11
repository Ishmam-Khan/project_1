from odoo import fields, models, api


class ResCompany(models.Model):
    _inherit = "res.company"

    tender_product_id = fields.Many2one(
        'product.template',
        string='Tender Product'
    )
    bg_commission_percentage = fields.Float(
        string='BG Commission Percentage',
        default=0.0
    )
    bg_margin_percentage = fields.Float(
        string='BG Margin Percentage',
        default=0.0
    )
    bg_vat_percentage = fields.Float(
        string='BG VAT Percentage',
        default=0.0
    )

    pg_commission_percentage = fields.Float(
        string='PG Commission Percentage',
        default=0.0
    )
    pg_margin_percentage = fields.Float(
        string='PG Margin Percentage',
        default=0.0
    )
    pg_vat_percentage = fields.Float(
        string='PG VAT Percentage',
        default=0.0
    )

    apg_commission_percentage = fields.Float(
        string='APG Commission Percentage',
        default=0.0
    )
    apg_margin_percentage = fields.Float(
        string='APG Margin Percentage',
        default=0.0
    )
    apg_vat_percentage = fields.Float(
        string='APG VAT Percentage',
        default=0.0
    )


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tender_product_id = fields.Many2one(
        comodel_name="product.template",
        related="company_id.tender_product_id",
        string="Tender Product", readonly=False
    )

    bg_commission_percentage = fields.Float(
        string='BG Commission Percentage',
        config_parameter='pasha_tender.bg_commission_percentage',
        default=0.0
    )

    bg_margin_percentage = fields.Float(
        string='BG Margin Percentage',
        config_parameter='pasha_tender.bg_margin_percentage',
        default=0.0
    )
    bg_vat_percentage = fields.Float(
        string='BG VAT Percentage',
        config_parameter='pasha_tender.bg_vat_percentage',
        default=0.0
    )

    bank_vat_percentage = fields.Float(
        string='Bangladesh Bank VAT Percentage',
        config_parameter='pasha_tender.bank_vat_percentage',
        default=0.0
    )

    pg_commission_percentage = fields.Float(
        string='PG Commission Percentage',
        config_parameter='pasha_tender.pg_commission_percentage',
        default=0.0
    )

    pg_margin_percentage = fields.Float(
        string='PG Margin Percentage',
        config_parameter='pasha_tender.pg_margin_percentage',
        default=0.0
    )
    pg_vat_percentage = fields.Float(
        string='PG VAT Percentage',
        config_parameter='pasha_tender.pg_vat_percentage',
        default=0.0
    )

    apg_commission_percentage = fields.Float(
        string='APG Commission Percentage',
        config_parameter='pasha_tender.apg_commission_percentage',
        default=0.0
    )

    apg_margin_percentage = fields.Float(
        string='APG Margin Percentage',
        config_parameter='pasha_tender.apg_margin_percentage',
        default=0.0
    )
    apg_vat_percentage = fields.Float(
        string='APG VAT Percentage',
        config_parameter='pasha_tender.apg_vat_percentage',
        default=0.0
    )
