from odoo import models, fields, api
from collections import defaultdict
from datetime import datetime

class SalesCustomerReportWizard(models.TransientModel):
    _name = 'sales.delivery.customer.report.wizard'
    _description = 'Customer-wise Sales Delivery Report Wizard'

    date_from = fields.Date(string='From Date', required=True)
    date_to = fields.Date(string='To Date', required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, required=True)
    product_ids = fields.Many2many('product.product', string='Products', required=True)

    def get_customer_project_report_data(self):
        result = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {
            'description': '',
            'contract_qty': 0,
            'delivered': 0,
            'inspected': 0,
            'remaining': 0,
        })))  # customer > project > product

        SaleOrderLine = self.env['sale.order.line'].sudo()
        InspectionLine = self.env['stock.picking.inspection.line'].sudo()

        domain = [
            ('order_id.state', 'in', ['sale', 'done']),
            ('order_id.date_order', '>=', self.date_from),
            ('order_id.date_order', '<=', self.date_to),
            ('order_id.company_id', '=', self.company_id.id),
        ]
        if self.product_ids:
            domain.append(('product_id', 'in', self.product_ids.ids))

        order_lines = SaleOrderLine.search(domain)

        for line in order_lines:
            partner = line.order_id.partner_id
            project = line.order_id.project_id
            product = line.product_id

            inspected_qty = sum(InspectionLine.search([
                ('product_id', '=', product.id),
                ('sale_stock_picking_id.origin', '=', line.order_id.name),
                ('sale_stock_picking_id.state', 'in', ['sale', 'done'])
            ]).mapped('inspected_pass_qty'))

            values = result[partner.name][project.name][product.name]
            values['description'] = line.name
            values['contract_qty'] += line.product_uom_qty
            values['delivered'] += line.qty_delivered
            values['inspected'] += inspected_qty
            values['remaining'] = values['contract_qty'] - values['delivered']

        return {
            'report_data': {
                cust: {
                    proj: dict(prod_data)
                    for proj, prod_data in projects.items()
                }
                for cust, projects in result.items()
            },
            'company_id': self.company_id.name,
            'date_from': self.date_from.strftime('%Y-%m-%d'),
            'date_to': self.date_to.strftime('%Y-%m-%d'),
        }

    def download_ppl_customer_delivery_xlsx(self):
        report = self.env.ref("sales_delivery_report.customer_ppl_project_report_xlsx")
        data = self.get_customer_project_report_data()
        action = report.report_action(self, data=data)
        action.update({'close_on_report_download': True})
        return action
