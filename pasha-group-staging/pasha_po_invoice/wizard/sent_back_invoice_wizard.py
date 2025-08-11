from odoo import _, fields, models
from odoo.exceptions import ValidationError


class SentBackWizardInvoice(models.TransientModel):
    _name = 'sent.back.wizard.invoice'
    _description = "Sent Back Wizard Invoice"

    note = fields.Text(string='Note')

    def send_back_invoice(self):
        invoice_id = self.env.context.get('active_id')
        invoice = self.env['account.move'].browse(invoice_id)
        if not invoice_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = invoice.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', invoice.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['invoice.approval.history'].create({
                'action_type': 'sent_back',
                'invoice_id': invoice_id,
                'stage_id': invoice.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            invoice.write({'stage_id': previous_stage.id})
        else:
            raise ValidationError(_("No previous stage found to send back."))
