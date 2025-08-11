from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_farmer = fields.Boolean(string="Is a Farmer", default=False)
    is_society_manager = fields.Boolean(string="Is a Manager", default=False)

    # Basic Farmer Info
    name = fields.Char(string="Name")
    father_or_husband_name = fields.Char(string="Father/Husband Name")
    village = fields.Char(string="Village")
    post_office = fields.Char(string="Post Office")
    district = fields.Char(string="District")
    sub_district = fields.Char(string="Sub-District")
    nationality = fields.Char(string="Nationality")
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ], string="Gender")

    marital_status = fields.Selection([
        ('married', 'Married'),
        ('unmarried', 'Unmarried'),
    ], string="Marital Status")

    nid_number = fields.Char(string="NID Number", size=17)
    mobile_number = fields.Char(string="Mobile Number", size=11)

    # Livestock Info
    cow_native_cross = fields.Integer(string="Cow (Native/Cross)")
    heifer_native_cross = fields.Integer(string="Heifer (Native/Cross) 1 to 1.5 years")
    ox_native_cross = fields.Integer(string="Ox (Native/Cross)")
    calf_native_cross = fields.Integer(string="Calf (Native/Cross) less than 6 months")

    daily_milk_production = fields.Float(string="Daily Milk Production (Litre)")

    milk_manufacture_system = fields.Selection([
        ('local', 'Local Hat-Bazar'),
        ('ghosh', 'Ghosh'),
        ('manufacturer', 'Milk Manufacturer'),
    ], string="Milk Manufacture System")

    institution = fields.Char(string="Institution")
    reason_to_leave_institution = fields.Text(string="Reason to Leave Manufacturing Institution")

    # Transaction Description
    transaction_type = fields.Selection([
        ('bank', 'Bank'),
        ('mobile_banking', 'Mobile Banking'),
    ], string="Transaction Description")

    # Bank Details
    bank_name = fields.Char(string="Bank Name")
    bank_branch = fields.Char(string="Bank Branch")
    bank_account_number = fields.Char(string="Bank Account Number")
    bank_account_holder = fields.Char(string="Bank Account Holder")
    bank_routing_number = fields.Char(string="Bank Routing Number")

    # Mobile Banking
    bkash_account_number = fields.Char(string="Bkash Account Number")
    bkash_account_holder = fields.Char(string="Bkash Account Holder")

    @api.constrains('nid_number')
    def _check_nid_number(self):
        for rec in self:
            if rec.nid_number and (not rec.nid_number.isdigit() or len(rec.nid_number) != 17):
                raise ValidationError(_("NID Number must be exactly 17 digits."))

    @api.constrains('mobile_number')
    def _check_mobile_number(self):
        for rec in self:
            if rec.mobile_number and (not rec.mobile_number.isdigit() or len(rec.mobile_number) != 11):
                raise ValidationError(_("Mobile Number must be exactly 11 digits."))
