from odoo import api, models, fields

class Animal(models.Model):
    _name = 'dairy.farm.animal'
    _description = 'Dairy Farm Animal'
    _inherit = ['mail.thread']
    _order = 'name'

    name = fields.Char(string='Animal ID', required=True, readonly=True, copy=False, default='New')
    remarks = fields.Text(string="Remarks")
    animal_name = fields.Char(string='Animal Name', required=True)
    animal_type_id = fields.Many2one(
        'dairy.animal.type',
        string='Animal Type',
        required=False
    )
    breed = fields.Char(string='Breed')
    color = fields.Char(string='Color')
    birth_date = fields.Date(string='Birth Date')
    current_age = fields.Integer(string='Current Age', compute='_compute_current_age', store=True)
    weight_at_birth = fields.Float(string='Weight at Birth')
    age_at_first_service = fields.Integer(string='Age at First Service')
    # animal_attribute_line_ids = fields.One2many(
    #     'animal.attribute.line', 'animal_attribute_id', string="Lines"
    # )
    milk_sheet_ids = fields.One2many('dairy.milk.sheet', 'animal_id', string="Milk Sheets")
    health_ids = fields.One2many('dairy.farm.animal.health', 'animal_id', string="Health Records")
    breeding_ids = fields.One2many('breeding.record', 'animal_id', string='Breeding History')
    weight_ids = fields.One2many('animal.weight', 'animal_id', string='Weight Record')
    milk_inventory_line_ids = fields.One2many('milk.inventory.line', 'animal_id', string="Milk Inventory Records")

    @api.depends('birth_date')
    def _compute_current_age(self):
        for record in self:
            if record.birth_date:
                record.current_age = fields.Date.today().year - record.birth_date.year
            else:
                record.current_age = 0

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('dairy.farm.animal') or 'New'
        return super().create(vals)

    def action_open_remark_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Remark',
            'res_model': 'remark.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'animal_id': self.id,
            }
        }


class DairyMilkSheet(models.Model):
    _name = 'dairy.milk.sheet'
    _description = 'Daily Milk Sheet'

    animal_id = fields.Many2one('dairy.farm.animal', string="Animal Name")
    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    am_total = fields.Float(string="Am Total")
    noon_total = fields.Float(string="Noon Total")
    pm_total = fields.Float(string="Pm Total")
    full_total = fields.Float(string="Full Total", compute='_compute_full_total', store=True)

    @api.depends('am_total', 'noon_total', 'pm_total')
    def _compute_full_total(self):
        for rec in self:
            rec.full_total = (rec.am_total or 0.0) + (rec.noon_total or 0.0) + (rec.pm_total or 0.0)


class AnimalHealth(models.Model):
    _name = 'dairy.farm.animal.health'
    _description = 'Animal Health'
    _order = 'date desc'

    name = fields.Char(
        string='Name',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('dairy.farm.animal.health')
    )

    animal_id = fields.Many2one('dairy.farm.animal', string='Animal Name', required=True)
    date = fields.Date(string='Date', required=True)
    event_type = fields.Selection([
        ('monthly', 'Monthly'),
        ('half_yearly', 'Half Yearly'),
        ('yearly', 'Yearly'),
    ], string='Health Event Type', required=True)

    vet_name = fields.Char(string='Name of Vet', required=True)
    diagnosis = fields.Char(string='Diagnosis')
    treatment = fields.Text(string='Treatment')
    cost = fields.Float(string='Cost Of Treatment')

    user_id = fields.Many2one('res.users', string='User', default=lambda self: self.env.uid)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)



# models/breeding_record.py
class BreedingRecord(models.Model):
    _name = 'breeding.record'
    _description = 'Breeding Record'

    animal_id = fields.Many2one('dairy.farm.animal', string="Animal Name")
    heat_date = fields.Date(string='Heat Date')
    breed_date = fields.Date(string='Breed Date')
    pregnancy_diagnosis_date = fields.Date(string='Pregnancy Diagnosis Date')
    date_due_to_calve = fields.Date(string='Date Due To Calve')
    calved_date = fields.Date(string='Calved Date')
    calving_notes = fields.Text(string='Calving Notes')
    age_of_cow_at_calving = fields.Integer(string='Age of Cow At Calving')


class Weight(models.Model):
    _name = 'animal.weight'
    _description = 'Animal Weight'

    animal_id = fields.Many2one('dairy.farm.animal', string="Animal Name")
    date_recorded = fields.Date(string='Date Recorded')
    age = fields.Integer(string='Age as Period')
    weight = fields.Float(string='Weight(kgs)')


