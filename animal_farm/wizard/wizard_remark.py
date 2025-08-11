from odoo import models, fields, api
from odoo.exceptions import UserError


class RemarkWizard(models.TransientModel):
    _name = 'remark.wizard'
    _description = 'Add Remark Wizard'

    reference_id = fields.Many2one('dairy.farm.animal', string="Reference", readonly=True)
    remarks = fields.Text(string="Remarks")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('animal_id'):
            res['reference_id'] = self.env.context['animal_id']
        return res

    def action_submit_remark(self):
        animal_id = self.env.context.get('animal_id')
        if animal_id:
            record = self.env['dairy.farm.animal'].browse(animal_id)
            record.remarks = self.remarks or ''
            record.message_post(body=f"Remark added: {self.remarks or 'No remark provided.'}")
        else:
            raise UserError("No animal reference found in context.")


