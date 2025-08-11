from odoo import models, fields, api

class RemarkWizard(models.TransientModel):
    _name = 'remark.wizard'
    _description = 'Add Remark Wizard'

    reference = fields.Char(string="Reference", readonly=True)
    remarks = fields.Text(string="Remarks")

    def action_submit_remark(self):
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')

        if active_model and active_id:
            record = self.env[active_model].browse(active_id)
            # Post to chatter or implement custom logic
            record.message_post(body=f"🐄 Remark: {self.remarks}")
