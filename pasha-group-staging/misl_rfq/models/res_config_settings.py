from odoo import fields, models, api


class ResCompany(models.Model):
    _inherit = "res.company"

    po_vendor_id = fields.Many2one(
        'res.partner',
        string="Vendor For Loca Purchase"
    )


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    po_vendor_id = fields.Many2one(
        comodel_name='res.partner',
        related="company_id.po_vendor_id",
        string="Vendor For Local Purchase", readonly=False
    )
