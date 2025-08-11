from odoo import api, fields, models, _
from datetime import datetime, date, timedelta


class StockReportWizard(models.TransientModel):
    _name = 'stock.report.wizard'
    _description = 'Stock Report Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    product_ids = fields.Many2many('product.product', string="Products", required=True)
    location_id = fields.Many2one('stock.location', string="Location", required=True)
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    def get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        if self.product_ids:
            products = self.env['product.product'].sudo().search([('id', 'in', self.product_ids.ids)])
        else:
            products = self.env['product.product'].sudo().search([])

        for product in products:
            move_line = self.env['stock.move.line'].sudo()

            opening_in = sum(move_line.search([('product_id', '=', product.id),
                                               ('location_dest_id', '=', self.location_id.id),
                                               ('date', '<=', date_from),
                                               ('state', '=', 'done')]).mapped('quantity'))

            opening_out = sum(move_line.search([('product_id', '=', product.id),
                                                ('location_id', '=', self.location_id.id),
                                                ('date', '<=', date_from),
                                                ('state', '=', 'done')]).mapped('quantity'))

            opening_qty = opening_in - opening_out

            total_incoming = sum(move_line.search([('product_id', '=', product.id),
                                                   ('location_dest_id', '=', self.location_id.id),
                                                   ('date', '>=', date_from),
                                                   ('date', '<=', date_to),
                                                   ('state', '=', 'done')]).mapped('quantity'))

            total_outgoing = sum(move_line.search([('product_id', '=', product.id),
                                                   ('location_id', '=', self.location_id.id),
                                                   ('date', '>=', date_from),
                                                   ('date', '<=', date_to),
                                                   ('state', '=', 'done')]).mapped('quantity'))

            closing_qty = opening_qty + total_incoming - total_outgoing

            product_dict = {
                'id': product.id,
                'name': product.display_name,
                'product_uom': product.uom_id.name,
                'opening_qty': opening_qty,
                'total_incoming': total_incoming,
                'total_outgoing': total_outgoing,
                'closing_qty': closing_qty,
            }

            report_data.append(product_dict)

        return {'report_data': report_data}


    def download_excel_action(self):
        report = self.env.ref("inventory_report.main_stock_report_xlxs_action")
        data = self.get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
