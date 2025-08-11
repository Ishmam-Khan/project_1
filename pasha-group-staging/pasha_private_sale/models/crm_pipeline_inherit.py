from odoo import fields, models, api
from odoo.exceptions import UserError


class Lead(models.Model):
    _inherit = 'crm.lead'

    estimated_manpower_cost = fields.Float('Estimated Manpower Cost(TK)')
    raw_material_cost = fields.Float('Raw Material Cost(TK)')
    overhead_cost = fields.Float('Overhead Cost(Tk)')
    delivery_cost = fields.Float('Delivery Cost(Tk)')

    financial_cost = fields.Float('Financial Cost(Tk)')
    delivery_time = fields.Datetime('Delivery Time')
    delivery_system = fields.Char('Delivery System')
    legal_documents = fields.Binary('Legal Documents')
    technical_specification = fields.Char('Technical Specification')
    next_stage_is_won = fields.Boolean('Next Stage is Won', default=False)
    is_approver = fields.Boolean(
        compute='_compute_is_approver',
        string='Is Approver',
        store=False
    )

    @api.depends('stage_id.user_ids')
    def _compute_is_approver(self):
        for record in self:
            record.is_approver = self.env.user in record.stage_id.user_ids

    def approve(self):
        for rec in self:
            current_stage = rec.stage_id
            if self.env.user not in current_stage.user_ids:
                raise UserError("You are not allowed to approve this lead.")
            next_stage = self.env['crm.stage'].search([
                ('sequence', '>', current_stage.sequence)
            ], order='sequence ASC', limit=1)

            second_next_stage = self.env['crm.stage'].search([
                ('sequence', '>', next_stage.sequence)
            ], order='sequence ASC', limit=1)

            if second_next_stage:
                rec.next_stage_is_won = second_next_stage.is_won if second_next_stage else False

            rec.stage_id = next_stage.id
