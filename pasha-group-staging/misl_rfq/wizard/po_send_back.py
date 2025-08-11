from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class SentBackWizardPurchase(models.TransientModel):
    _name = 'sent.back.wizard.po'
    _description = 'PO Sent Back Wizard'

    note = fields.Text(string='Note')

    def send_back_po(self):
        po_id = self.env.context.get('active_id')
        po = self.env['purchase.order'].browse(po_id)
        if not po_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = po.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', po.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage :
            self.env['po.approval.history'].create({
                'action_type': 'sent_back',
                'po_id': po_id,
                'stage_id': po.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            po.write({'stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError(_("You are not allowed to approve this stage."))
        else:
            raise ValidationError(_("No previous stage found to send back."))
