from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class ManureStorage(models.Model):
    _name = 'manure.storage'
    _description = 'Manure Storage'

    name = fields.Char(string="Storage Name", required=True)
    location = fields.Char(string="Location")
    capacity = fields.Float(string="Capacity (tons)")
    current_volume = fields.Float(string="Current Volume (tons)")
    farmer_id = fields.Many2one('res.partner', string='Farmer')

    def write(self, vals):
        if 'capacity' in vals:
            for record in self:
                _logger.info(f"Changing capacity of {record.name} from {record.capacity} to {vals['capacity']}")
        return super(ManureStorage, self).write(vals)


class ManureApplication(models.Model):
    _name = 'manure.application'
    _description = 'Manure Application'

    name = fields.Char(string="Application Reference", required=True)
    date = fields.Date(string="Application Date")
    field_location = fields.Char(string="Field Location")
    amount_applied = fields.Float(string="Amount Applied (tons)")
    applied_by = fields.Many2one('res.users', string="Applied By")


class ManureComposting(models.Model):
    _name = 'manure.composting'
    _description = 'Manure Composting'

    name = fields.Char(string="Compost Batch ID", required=True)
    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    status = fields.Selection([
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed')
    ], string="Status", default='ongoing')
    notes = fields.Text(string="Notes")

