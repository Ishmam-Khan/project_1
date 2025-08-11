from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class SentBackWizardRfq(models.TransientModel):
    _name = 'sent.back.wizard.rfq'
    _description = 'RFQ Sent Back Wizard'

    note = fields.Text(string='Note')

    def send_back_rfq(self):
        rfq_id = self.env.context.get('active_id')
        rfq = self.env['request.for.quotation'].browse(rfq_id)
        if not rfq_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = rfq.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', rfq.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order='sequence desc', limit=1
        )

        if previous_stage:
            # Log the send back action in approval history
            self.env['rfq.approval.history'].create({
                'action_type': 'sent_back',
                'rfq_id': rfq_id,
                'stage_id': rfq.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            rfq.write({'stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError(_("You are not allowed to approve this stage."))
        else:
            raise ValidationError(_("No previous stage found to send back."))