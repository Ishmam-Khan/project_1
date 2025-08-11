from odoo import fields, models


class SentBackMoneyWizard(models.TransientModel):
    _name = 'approval.budget.sent.back.wizard'
    _description = 'Approval Send Back'

    notes = fields.Text(string="Send Back Notes")

    def button_confirm_sent_back(self):
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        record = self.env[active_model].browse(active_id)
        record.sent_approval_back(notes=self.notes, is_send_back=True)
        return {'type': 'ir.actions.act_window_close'}
