from odoo import models, fields


class ResCompany(models.Model):
    _inherit = "res.company"

    factory_address = fields.Text(string="Factory Address")
    fax = fields.Char(string="Fax")
    short_code = fields.Char("Company Short Code")
