from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date, datetime, timedelta, timezone

class ProjectTask(models.Model):
    _inherit = 'project.task'

    start_time = fields.Datetime(string='Start Time', help="Specify the start time")
    end_time = fields.Datetime(string='End Time', help="Specify the end time")
    allocated_hours = fields.Float(string="Allocated Hours", required=True)
    can_edit_deadline = fields.Boolean(
        string="Has Deadline change access",
        compute='_compute_can_edit_deadline',
        store=False,
    )
    @api.constrains('start_time', 'end_time')
    def _check_time_logic(self):
        for rec in self:
            if rec.start_time and rec.end_time and rec.start_time >= rec.end_time:
                raise ValidationError("Start Time must be before End Time.")

    @api.depends('user_ids')
    def _compute_can_edit_deadline(self):
        for rec in self:
            if self.env.user.has_group('deadline_assigned.group_deadline_update_user'):
                rec.can_edit_deadline = True
            else:
                rec.can_edit_deadline = False

    # @api.model_create_multi
    # def create(self, vals_list):
    #     records = super().create(vals_list)
    #     records._compute_can_edit_deadline()
    #     return records
    #
    # @api.model_create_multi
    # def write(self, vals_list):
    #     records = super().create(vals_list)
    #     records._compute_can_edit_deadline()
    #     return records


    @api.constrains('allocated_hours')
    def _check_allocated_hours_positive(self):
        for rec in self:
            if rec.allocated_hours <= 0.0:
                raise ValidationError(_("Allocated Hours must be greater than 0."))

    # @api.depends()
    # def _compute_can_edit_deadline(self):
    #     for rec in self:
    #         rec.can_edit_deadline = self.env.user.has_group('deadline_assigned.group_deadline_update_user')

