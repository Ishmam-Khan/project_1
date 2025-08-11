# models/config.py
from odoo import models, fields

class AnimalType(models.Model):
    _name = 'dairy.animal.type'
    _description = 'Animal Type'
    _rec_name = 'name'

    name = fields.Char(string='Animal Type', required=True)


class AnimalBreed(models.Model):
    _name = 'dairy.animal.breed'
    _description = 'Animal Breed'
    _rec_name = 'name'

    name = fields.Char(string='Animal Breed', required=True)


class AnimalHealth(models.Model):
    _name = 'dairy.animal.health'
    _description = 'Animal Health'
    _rec_name = 'name'

    name = fields.Char(string='Health Event Type', required=True)


class ManureType(models.Model):
    _name = 'dairy.manure.type'
    _description = 'Manure Type'
    _rec_name = 'name'

    name = fields.Char(string='Manure Type', required=True)


class FarmEquipment(models.Model):
    _name = 'dairy.farm.equipment'
    _description = 'Farm Equipment'
    _rec_name = 'name'

    name = fields.Char(string='Equipment', required=True)
