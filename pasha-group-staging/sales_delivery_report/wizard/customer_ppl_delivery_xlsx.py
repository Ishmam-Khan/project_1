from odoo import models
from collections import defaultdict
from datetime import datetime


class DeliverySummaryXlsxReport(models.AbstractModel):
    _name = 'report.sales_delivery_report.customer_ppl_delivery_report'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Customer and Project-wise Delivery Summary XLSX'

    def generate_xlsx_report(self, workbook, data, wizard):
        date_from = datetime.strptime(data['date_from'], '%Y-%m-%d')
        date_to = datetime.strptime(data['date_to'], '%Y-%m-%d')
        company_id = data['company_id']

        worksheet = workbook.add_worksheet("Summary Report")

        # Styles
        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#F4B084', 'border': 1, 'align': 'center', 'text_wrap': True})
        header_sub_format = workbook.add_format({'bold': True, 'bg_color': '#DDEBF7', 'border': 1, 'align': 'center', 'text_wrap': True})
        cell_format = workbook.add_format({'border': 1, 'align': 'right'})
        total_format = workbook.add_format({'bold': True, 'bg_color': '#FFFF99', 'align': 'right', 'border': 1})
        text_center = workbook.add_format({'align': 'center', 'border': 1})
        text_left = workbook.add_format({'align': 'left', 'border': 1})

        row = 0
        worksheet.merge_range(row, 0, row, 4, "Date", header_format)
        worksheet.merge_range(row, 5, row, 6, datetime.today().strftime('%d/%m/%Y'), header_format)
        row += 1
        worksheet.merge_range(row, 0, row, 25, f"Total Delivery & Stock Summary ({date_from.year}-{date_to.year})", title_format)
        row += 2

        OrderLine = self.env['sale.order.line'].sudo()
        StockLine = self.env['stock.picking.inspection.line'].sudo()

        lines = OrderLine.search([
            ('order_id.date_order', '>=', date_from),
            ('order_id.date_order', '<=', date_to),
            ('order_id.state', 'in', ['sale', 'done']),
            ('order_id.company_id', '=', company_id)
        ])

        product_map = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {
            'contract_qty': 0,
            'inspected': 0,
            'delivered': 0,
            'remaining': 0
        })))

        for line in lines:
            partner = line.order_id.partner_id.name
            project = line.order_id.project_id.name or 'N/A'
            product = line.product_id.display_name

            inspected_qty = sum(StockLine.search([
                ('product_id', '=', line.product_id.id),
                ('sale_stock_picking_id.origin', '=', line.order_id.name),
                ('sale_stock_picking_id.state', 'in', ['sale', 'done'])
            ]).mapped('inspected_pass_qty'))

            contract = product_map[product][partner][project]
            contract['contract_qty'] += line.product_uom_qty
            contract['delivered'] += line.qty_delivered
            contract['inspected'] += inspected_qty
            contract['remaining'] = contract['contract_qty'] - contract['delivered']

        partners_projects = defaultdict(list)
        for product in product_map:
            for partner in product_map[product]:
                for project in product_map[product][partner]:
                    if project not in partners_projects[partner]:
                        partners_projects[partner].append(project)

        left_headers = ['Product Variant Name / Item', 'Description / Size']
        col = 0
        for h in left_headers:
            worksheet.write(row, col, h, header_format)
            col += 1

        start_col = 2
        for partner in sorted(partners_projects):
            num_projects = len(partners_projects[partner])
            worksheet.merge_range(row, start_col, row, start_col + (4 * num_projects - 1), f"Customer: {partner}", header_format)
            start_col += 4 * num_projects

        row += 1
        col = 2
        for partner in sorted(partners_projects):
            for project in partners_projects[partner]:
                worksheet.merge_range(row, col, row, col + 3, f"Project: {project}", header_sub_format)
                col += 4

        row += 1
        col = 2
        for partner in sorted(partners_projects):
            for project in partners_projects[partner]:
                worksheet.write(row, col + 0, 'Contract Qty', header_sub_format)
                worksheet.write(row, col + 1, 'Inspection Completed', header_sub_format)
                worksheet.write(row, col + 2, 'Delivered', header_sub_format)
                worksheet.write(row, col + 3, 'Remaining', header_sub_format)
                col += 4

        worksheet.merge_range(row - 2, col, row, col, 'Total Contract Qty.', header_format); col += 1
        worksheet.merge_range(row - 2, col, row, col, 'Total Inspected', header_format); col += 1
        worksheet.merge_range(row - 2, col, row, col, 'Total Delivered', header_format); col += 1
        worksheet.merge_range(row - 2, col, row, col, 'Total Remaining', header_format); col += 1

        row += 1
        col_start = 2
        total_data_columns = col - col_start
        final_totals = [0] * total_data_columns

        summary_totals = {'contract_qty': 0, 'inspected': 0, 'delivered': 0, 'remaining': 0}

        for product, partner_map in product_map.items():
            worksheet.write(row, 0, product, text_left)
            worksheet.write(row, 1, '', text_center)

            row_totals = {'contract_qty': 0, 'inspected': 0, 'delivered': 0, 'remaining': 0}
            col_idx = col_start
            for partner in sorted(partners_projects):
                for project in partners_projects[partner]:
                    vals = partner_map.get(partner, {}).get(project, {})
                    contract_qty = vals.get('contract_qty', 0)
                    inspected = vals.get('inspected', 0)
                    delivered = vals.get('delivered', 0)
                    remaining = vals.get('remaining', 0)

                    worksheet.write(row, col_idx + 0, contract_qty, cell_format)
                    worksheet.write(row, col_idx + 1, inspected, cell_format)
                    worksheet.write(row, col_idx + 2, delivered, cell_format)
                    worksheet.write(row, col_idx + 3, remaining, cell_format)

                    final_totals[col_idx - col_start + 0] += contract_qty
                    final_totals[col_idx - col_start + 1] += inspected
                    final_totals[col_idx - col_start + 2] += delivered
                    final_totals[col_idx - col_start + 3] += remaining

                    row_totals['contract_qty'] += contract_qty
                    row_totals['inspected'] += inspected
                    row_totals['delivered'] += delivered
                    row_totals['remaining'] += remaining

                    col_idx += 4

            worksheet.write(row, col_idx + 0, row_totals['contract_qty'], total_format)
            worksheet.write(row, col_idx + 1, row_totals['inspected'], total_format)
            worksheet.write(row, col_idx + 2, row_totals['delivered'], total_format)
            worksheet.write(row, col_idx + 3, row_totals['remaining'], total_format)

            summary_totals['contract_qty'] += row_totals['contract_qty']
            summary_totals['inspected'] += row_totals['inspected']
            summary_totals['delivered'] += row_totals['delivered']
            summary_totals['remaining'] += row_totals['remaining']

            row += 1

        # Final Grand Total Row
        worksheet.write(row, 0, 'Total =', total_format)
        worksheet.write(row, 1, '', total_format)

        col_idx = col_start
        for value in final_totals:
            worksheet.write(row, col_idx, value, total_format)
            col_idx += 1

        summary_col_idx = col_idx - 4
        worksheet.write(row, summary_col_idx + 0, summary_totals['contract_qty'], total_format)
        worksheet.write(row, summary_col_idx + 1, summary_totals['inspected'], total_format)
        worksheet.write(row, summary_col_idx + 2, summary_totals['delivered'], total_format)
        worksheet.write(row, summary_col_idx + 3, summary_totals['remaining'], total_format)

        worksheet.freeze_panes(4, 2)
