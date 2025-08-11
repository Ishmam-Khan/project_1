# models/daily_milk_sheet.py
from odoo import api, models, fields
from datetime import date

class DailyMilkSheet(models.Model):
    _name = 'daily.milk.sheet'
    _description = 'Daily Milk Sheet'
    _rec_name = 'name'

    name = fields.Char(string='Reference', readonly=True, default='New')
    animal_id = fields.Many2one('dairy.farm.animal', string='Animal Name', required=True)
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')

    breed = fields.Char(related='animal_id.breed', string="Breed", store=True)
    user_id = fields.Many2one('res.users', default=lambda self: self.env.user, string='User')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    milk_line_ids = fields.One2many('animal.milk.record', 'sheet_id', string='Animal Milk Record')
    milk_measurement_ids = fields.One2many('milk.measurement', 'sheet_id', string='Milk Measurements')

    # Totals
    am_total = fields.Float(string="AM Milk Total", compute="_compute_totals")
    noon_total = fields.Float(string="Noon Milk Total", compute="_compute_totals")
    pm_total = fields.Float(string="PM Milk Total", compute="_compute_totals")
    total_milk = fields.Float(string="Total Milk", compute="_compute_totals")


    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('daily.milk.sheet') or 'New'
        return super().create(vals)

    @api.depends('milk_line_ids')
    def _compute_totals(self):
        for rec in self:
            rec.am_total = sum(line.am_qty for line in rec.milk_line_ids)
            rec.noon_total = sum(line.noon_qty for line in rec.milk_line_ids)
            rec.pm_total = sum(line.pm_qty for line in rec.milk_line_ids)
            rec.total_milk = sum(line.total_qty for line in rec.milk_line_ids)


# models/animal_milk_record.py

class AnimalMilkRecord(models.Model):
    _name = 'animal.milk.record'
    _description = 'Animal Milk Record'

    sheet_id = fields.Many2one('daily.milk.sheet', string="Milk Sheet")
    date = fields.Date(string="Date", default=fields.Date.context_today)
    animal_id = fields.Many2one('dairy.farm.animal',  related='sheet_id.animal_id',string="Animal Name")
    # animal_id = fields.Many2one('dairy.farm.animal', string="Animal Name", domain="[('id', '=', parent.animal_id)]")
    am_qty = fields.Float(string="AM Qty")
    noon_qty = fields.Float(string="Noon Qty")
    pm_qty = fields.Float(string="PM Qty")
    total_qty = fields.Float(string="Total", compute="_compute_total_qty", store=True)
    unit = fields.Selection([('l', 'L')], string="Unit", default='l')

    @api.depends('am_qty', 'noon_qty', 'pm_qty')
    def _compute_total_qty(self):
        for rec in self:
            rec.total_qty = rec.am_qty + rec.noon_qty + rec.pm_qty

    # @api.model
    # def create(self, vals):
    #     # Automatically set animal_id from sheet if not manually specified
    #     if vals.get('sheet_id') and not vals.get('animal_id'):
    #         sheet = self.env['daily.milk.sheet'].browse(vals['sheet_id'])
    #         if sheet.animal_id:
    #             vals['animal_id'] = sheet.animal_id.id
    #     return super().create(vals)


class MilkMeasurement(models.Model):
    _name = 'milk.measurement'
    _description = 'Milk Measurement'

    sheet_id = fields.Many2one('daily.milk.sheet', string='Milk Sheet')
    date = fields.Date(string='Date', default=fields.Date.context_today)
    animal_id = fields.Many2one('dairy.farm.animal', string='Animal Name')
    fat_percent = fields.Float(string='Fat %')
    lactose_percent = fields.Float(string='Lactose %')
    protein_percent = fields.Float(string='Protein %')
    acidity_percent = fields.Float(string='Acidity %')

