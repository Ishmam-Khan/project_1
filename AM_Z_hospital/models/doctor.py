# models/doctor.py
from odoo import models, fields

class Doctor(models.Model):
    _name = 'hospital.doctor'
    _description = 'Doctor'

    name = fields.Char(string='Name', required=True)
    specialization = fields.Char(string='Specialization')
    email = fields.Char(string='Email')
    phone = fields.Char(string='Phone')
