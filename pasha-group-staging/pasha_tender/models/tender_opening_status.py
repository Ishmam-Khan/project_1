from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class TenderOpening(models.Model):
    _name = 'tender.opening.status'
    _description = 'Tender Opening Status'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Package No/PE', default='New')
    capacity = fields.Char(string='Capacity')
    quantity = fields.Float(string='Quantity', tracking=True)
    opening_date = fields.Date(string='Opening Date')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    tender_opening_status_line_ids = fields.One2many('tender.opening.status.line', 'tender_opening_status_id', string='Tender Opening Lines')


class TenderOpeningLine(models.Model):
    _name = 'tender.opening.status.line'
    _description = 'Tender Opening Status Line'

    tender_opening_status_id = fields.Many2one('tender.opening.status', string='Tender Opening Status')
    bidder_id = fields.Many2one('res.partner', string='Bidder')
    product_id = fields.Many2one(comodel_name='product.product', string='Product', ondelete='restrict')
    quoted_price = fields.Float(string='Quoted Price', default=0.0)
    unit_price = fields.Float(string='Unit Price', default=0.0)
    position = fields.Float(string='Position', compute='_compute_position')
    total_evaluated_loss_capital_price = fields.Float(string='Total Evaluated Loss Capital Price', default=0.0)
    estimated_amount = fields.Float(string='Estimated Amount')
    difference = fields.Float(string='Difference in %(+/-)')
    status_decision = fields.Selection([
        ('contract_sign_done', 'Contract Sign Done'),
        ('delivery_done', 'Delivery Done'),
        ('tec_done', 'TEC Done'),
        ('get_noa', 'Get NOA'),
        ('evaluation_on_going', 'Evaluation on going'),
    ], default='evaluation_on_going', string='Status Decision')
    remarks = fields.Text(string='Remarks')
    convenor = fields.Char( string='Convenor')
    other_committee_member = fields.Text( string='Other Committee Member')

    @api.depends('tender_opening_status_id', 'total_evaluated_loss_capital_price')
    def _compute_position(self):
        # Compute rank based on total_evaluated_loss_capital_price within each tender
        for record in self:
            if not record.tender_opening_status_id:
                continue
            # Get all lines of the current tender
            all_lines = record.tender_opening_status_id.tender_opening_status_line_ids.filtered(
                lambda l: l.total_evaluated_loss_capital_price is not None
            )
            # Sort by total evaluated price (lower is better)
            sorted_lines = all_lines.sorted(key=lambda l: l.total_evaluated_loss_capital_price)
            # Assign position (1-based index)
            for idx, line in enumerate(sorted_lines, start=1):
                line.position = idx

    @api.onchange('quoted_price', 'estimated_amount', 'tender_opening_id.quantity')
    def _onchange_quoted_price(self):
        try:
            for rec in self:
                if rec.tender_opening_status_id.quantity and rec.tender_opening_status_id.quantity != 0:
                    rec.unit_price = rec.quoted_price / rec.tender_opening_status_id.quantity
                else:
                    rec.unit_price = 0.0

                if rec.estimated_amount and rec.estimated_amount != 0:
                    rec.difference = ((rec.quoted_price - rec.estimated_amount) / rec.estimated_amount) * 100
                else:
                    rec.difference = 0.0
        except ZeroDivisionError as e:
            raise ValidationError(f"Total Quantity cannot be zero. {e}")

