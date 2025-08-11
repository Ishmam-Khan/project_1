from odoo import api, fields, models


class SentBackWizard(models.TransientModel):
    _name = 'approval.sent.back.wizard.vendor.payment'
    _description = 'Approval Send Back'

    notes = fields.Text(string="Send Back Notes")

    def button_confirm_sent_back(self):
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        record = self.env[active_model].browse(active_id)
        record.action_sent_back(notes=self.notes)
        return {'type': 'ir.actions.act_window_close'}