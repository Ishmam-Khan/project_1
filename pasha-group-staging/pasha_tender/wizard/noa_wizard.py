from odoo import models, fields, api, _
from odoo.exceptions import UserError


class NOAWizard(models.TransientModel):
    _name = "noa.wizard"
    _description = "Noa Wizard"

    tender_id = fields.Many2one('tender.floating', string='Tender')
    noa_date = fields.Date(string='NOA Date', default=fields.Date.today())
    pg_amount = fields.Float(string='Performance Guarantee Amount')
    apg_amount = fields.Float(string='Advance Performance Guarantee Amount')
    noa_line_ids = fields.One2many('noa.line.wizard', 'noa_id', string='Noa Lines')

    @api.model
    def default_get(self, fields):
        res = super(NOAWizard, self).default_get(fields)

        tender_id = self.env.context.get('default_tender_id')
        if tender_id:
            tender = self.env['tender.floating'].sudo().browse(tender_id)
            noa_lines = []
            for line in tender.tender_line_ids:
                noa_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                }))
            res.update({
                'tender_id': tender_id,
                'noa_line_ids': noa_lines,
            })

        return res

    def noa_confirm_button(self):
        for rec in self:
            for line in rec.noa_line_ids:
                if line.noa_qty <=0 or line.noa_price <= 0:
                    raise UserError(_("Award Line Quantity and Price must be greater than 0!"))

            rec.tender_id.noa_line_ids = [(0, 0, {
                'tender_id': rec.tender_id.id,
                'product_id': line.product_id.id,
                'noa_qty': line.noa_qty,
                'noa_price': line.noa_price,
            }) for line in rec.noa_line_ids]
            rec.tender_id.state = 'is_won'
            rec.tender_id.pg_amount = rec.pg_amount if rec.pg_amount else 0
            rec.tender_id.apg_amount = rec.apg_amount if rec.apg_amount else 0
            rec.tender_id.noa_receive_date = rec.noa_date
            rec.tender_id.final_qty = sum([line.noa_qty for line in rec.noa_line_ids])
            rec.tender_id.final_price = sum([line.noa_price for line in rec.noa_line_ids])
            rec.tender_id.message_post(body=_("Tender has been won!"))

class NOALineWizard(models.TransientModel):
    _name = "noa.line.wizard"
    _description = "Noa Line Wizard"

    noa_id = fields.Many2one('noa.wizard', string='Noa')
    tender_id = fields.Many2one('tender.floating', string='Tender')
    product_id = fields.Many2one('product.product', string='Product')
    noa_qty = fields.Float(string='Quantity')
    noa_price = fields.Float(string='Price')

