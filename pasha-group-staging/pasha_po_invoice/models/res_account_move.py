from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AccountInvoiceCustom(models.Model):
    _inherit = 'account.move'
    # _description = 'Account Move Modification For Brac'

    invoice_approval_history_ids = fields.One2many(
        comodel_name='invoice.approval.history',
        inverse_name='invoice_id',
        string="Approval History")
    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', compute='_compute_approval_config_id', store=True
    )

    def _get_default_approval_stage(self):
        return self.env['approval.line'].search(
            [('config_id.approval_type', '=', 'invoice'), ('company_id', '=', self.env.company.id)],
            order="sequence asc", limit=1
        ).id

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage",
        domain="[('config_id', '=', approval_config_id), ('company_id', '=', company_id), ('config_id', '!=', False)]",
        default=_get_default_approval_stage,
        copy=False, tracking=True,
    )

    is_user_approver = fields.Boolean(
        string='Is User Approver',
        compute='_compute_is_user_approver', default=False
    )
    picking_ids = fields.Many2many('stock.picking', string='Pickings')

    pic_count = fields.Integer(
        string="Picking Count", compute="_compute_picking_count", store=True
    )

    @api.depends('company_id')
    def _compute_approval_config_id(self):
        for record in self:
            approval = self.env['approval.config'].search(
                [('approval_type', '=', 'invoice'), ('company_id', '=', record.company_id.id)], limit=1,
            )
            record.approval_config_id = approval.id if approval else False

    @api.depends('picking_ids')
    def _compute_picking_count(self):
        for order in self:
            order.pic_count = len(order.picking_ids)

    @api.onchange('approval_config_id')
    def onchange_approval_config_id(self):
        for rec in self:
            if rec.approval_config_id:
                rec.stage_id = self.env["approval.line"].search([('config_id', '=', rec.approval_config_id.id)],
                                                                limit=1).id
    @api.depends('stage_id.user_ids', 'move_type')
    def _compute_is_user_approver(self):
        for rec in self:
            if rec.move_type == 'in_invoice':
                has_approval_access = self.env.user in rec.stage_id.user_ids
                rec.is_user_approver = has_approval_access
            else:
                rec.is_user_approver = None

    def action_view_pickings(self):
        """Return an action to view the pickings linked to this invoice."""
        self.ensure_one()
        action = {
            'type': 'ir.actions.act_window',
            'name': 'Related Pickings',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', self.picking_ids.ids)],
            'context': self._context,
        }
        return action

    def approve_invoice(self):
        for record in self:
            # Validation: Check if there are any product lines in the invoice
            if not record.invoice_line_ids:
                raise ValidationError(
                    _("No products added to the Account Invoice. Please add products to proceed.")
                )

            if record.move_type == 'in_invoice' and not record.invoice_date:
                raise ValidationError(
                    _("Please Select the Bill Date!")
                )

            if record.move_type == 'in_invoice' and record.invoice_line_ids:
                for line in record.invoice_line_ids:
                    if line.account_id.account_type == 'asset_fixed':
                        if not line.asset_user_id or not line.asset_location_id:
                            raise ValidationError(
                                _("Please Select Asset Location and Asset User!")
                            )

            # Validation: Check if the approval config exists
            approval_config = record.approval_config_id
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            # Current stage sequence
            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',  # Ascending order to get the immediate next stage
                limit=1
            )

            # Prepare history data for logging approval actions
            history_data = {
                'action_type': 'authorized',
                'invoice_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage:
                # Move to the next stage
                record.write({'stage_id': next_stage.id, 'state': 'draft'})
                self.env['invoice.approval.history'].create(history_data)

                # Check if the next stage is configured to send an email
            else:
                # If no next stage, check if it's the final stage
                final_stage = approval_config.approval_line_ids.filtered(lambda line: line.is_final())
                if record.stage_id == final_stage:
                    # Final stage: Confirm the invoice
                    record.action_post()
                    record.write({'state': 'posted'})  # Ensure state is updated correctly
                    self.env['invoice.approval.history'].create(history_data)
                else:
                    raise ValidationError(
                        _("No next stage found, but this is not marked as the final stage. Please check the approval configuration."))

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.invoice',  # The wizard model name remains the same
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'invoice_id': self.id,  # Pass the current record ID dynamically
            },
        }


class PurchaseinvoiceApproval(models.Model):
    _name = 'invoice.approval.history'
    _rec_name = 'invoice_id'
    _description = 'Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', 'Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back'),
            ('review', 'Review')
        ],
        required=True
    )
    invoice_id = fields.Many2one(
        comodel_name='account.move',
        string="Invoice ID",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)
    note = fields.Text('Note', translate=True)


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('invoice', 'Bill')], ondelete={'invoice': 'set default'})
