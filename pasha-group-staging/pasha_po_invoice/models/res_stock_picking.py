# -*- coding: utf-8 -*-
from odoo import models, api, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def action_create_invoice_from_picking(self):
        AccountMove = self.env['account.move']
        created_invoices = self.env['account.move']

        for picking in self:
            if picking.state != 'done' or picking.picking_type_code != 'incoming':
                continue

            # Check if already invoiced (based on invoice_origin)
            already_invoiced = AccountMove.search([
                ('move_type', '=', 'in_invoice'),
                ('invoice_origin', '=', picking.name),
                ('state', '!=', 'cancel'),
            ], limit=1)

            if already_invoiced:
                raise UserError(_(
                    "An invoice has already been created for picking %s."
                ) % picking.name)
            # end check invoice

            partner = picking.partner_id

            # Create empty invoice first (to pass as context to _prepare_account_move_line)
            invoice = AccountMove.create({
                'move_type': 'in_invoice',
                'partner_id': partner.id,
                'invoice_origin': picking.name,
                'picking_ids': self.ids,
            })

            invoice_lines = []

            product_qty = {mv.product_id.id: 0 for mv in self.move_ids}
            purchase_line_ids = self.move_ids.mapped('purchase_line_id.id')
            for mv in self.move_ids:
                product_qty[mv.product_id.id] += mv.quantity

            for product in product_qty:
                purchase_line = self.env['purchase.order.line'].sudo().search([('product_id', '=', product), ('id', 'in', purchase_line_ids)])
                line_vals = purchase_line._prepare_account_move_line(move=invoice)
                line_vals['quantity'] = product_qty[product]
                invoice_lines.append((0, 0, line_vals))

            if invoice_lines:
                invoice.write({'invoice_line_ids': invoice_lines})
                created_invoices += invoice

        if created_invoices:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'account.move',
                'view_mode': 'form',
                'res_id': created_invoices[0].id,
            }
        return {'type': 'ir.actions.act_window_close'}
