from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class SentBackWizardRfq(models.TransientModel):
    _name = 'sent.back.wizard.cs'
    _description = 'CS Sent Back Wizard'

    note = fields.Text(string='Note')

    def send_back_cs(self):
        cs_id = self.env.context.get('active_id')
        cs = self.env['comparative.statement'].browse(cs_id)
        if not cs_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = cs.approval_stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', cs.approval_stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order='sequence desc', limit=1
        )

        if previous_stage:
            # Log the send back action in approval history
            self.env['cs.approval.history'].create({
                'action_type': 'sent_back',
                'cs_id': cs_id,
                'stage_id': cs.approval_stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            cs.write({'approval_stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError(_("You are not allowed to approve this stage."))
        else:
            raise ValidationError(_("No previous stage found to send back."))