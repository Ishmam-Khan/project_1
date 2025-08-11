from odoo import models
from datetime import datetime

class LDReportXlsx(models.AbstractModel):
    _name = 'report.sales_delivery_report.ld_delivery_schedule_xlsx_report'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'LD Delivery Report XLSX'

    def generate_xlsx_report(self, workbook, data, wizard):
        worksheet = workbook.add_worksheet("LD Report")

        # Formats
        bold = workbook.add_format({'bold': True})
        center = workbook.add_format({'align': 'center', 'border': 1})
        right = workbook.add_format({'align': 'right', 'border': 1})
        money = workbook.add_format({'num_format': '$#,##0.00', 'border': 1, 'align': 'right'})
        date_format = workbook.add_format({'num_format': 'dd-mmm-yy', 'align': 'center', 'border': 1})
        header = workbook.add_format({'bold': True, 'bg_color': 'cyan', 'border': 1, 'align': 'center'})
        section_header = workbook.add_format({'bold': True, 'bg_color': '#BDD7EE', 'border': 1, 'align': 'center'})

        product = wizard.product_id
        project = wizard.project_id
        price_unit = product.lst_price

        row = 0
        worksheet.merge_range(row, 0, row, 9, f"LD Calculation of {product.name}", bold)
        row += 1
        worksheet.write(row, 0, "Project ID or Package No:", bold)
        worksheet.write(row, 1, project.name)
        worksheet.write(row, 8, "Date:", bold)
        worksheet.write(row, 9, datetime.today().strftime("%d-%m-%Y"))
        row += 2

        worksheet.merge_range(row, 0, row, 4, "Contractual Details", section_header)
        worksheet.merge_range(row, 5, row, 9, "LD Details", section_header)
        row += 1

        headers = [
            "Delivery Schedule",
            "Contractual Qty",
            "Item",
            "Unit Price (USD)",
            "Delivery Date",
            "Warehouse Arrival Date",
            "Delay Days",
            "Delivered Qty",
            "Total LD Amount in USD",
            "Warehouse Name"
        ]
        for col, h in enumerate(headers):
            worksheet.write(row, col, h, header)
            worksheet.set_column(col, col, 20)
        worksheet.set_row(row, 25)
        row += 1

        total_qty = 0
        total_ld = 0.0

        # Get all sale orders for this project and product within date range
        so_lines = self.env['sale.order.line'].search([
            ('order_id.project_id', '=', project.id),
            ('product_id', '=', product.id),
            ('order_id.state', 'in', ['sale', 'done']),
        ])

        delivery_schedules = []
        for line in so_lines:
            for sched in line.order_id.sale_delivery_schedule_line_ids.filtered(lambda s: wizard.date_from <= s.delivery_date <= wizard.date_to):
                delivery_schedules.append({
                    'schedule_date': sched.delivery_date,
                    'contractual_qty': line.product_uom_qty,
                    'item': product.display_name,
                    'price_unit': price_unit,
                    'delivery_date': sched.delivery_date,
                    'origin': line.order_id.name
                })

        for schedule in delivery_schedules:
            pickings = self.env['stock.picking'].search([
                ('origin', '=', schedule['origin']),
                ('state', '=', 'done'),
                ('move_ids_without_package.product_id', '=', product.id)
            ], order='date_done')

            for picking in pickings:
                date_done = picking.date_done.date()
                delay_days = max(0, (date_done - schedule['delivery_date']).days)
                qty = sum(line.quantity for line in picking.move_ids_without_package.filtered(lambda l: l.product_id == product))
                ld_amount = round(0.00075 * delay_days * price_unit * qty, 2)

                worksheet.write_datetime(row, 0, schedule['schedule_date'], date_format)
                worksheet.write_number(row, 1, schedule['contractual_qty'], right)
                worksheet.write(row, 2, schedule['item'], center)
                worksheet.write_number(row, 3, price_unit, money)
                worksheet.write_datetime(row, 4, schedule['delivery_date'], date_format)
                worksheet.write_datetime(row, 5, date_done, date_format)
                worksheet.write_number(row, 6, delay_days, center)
                worksheet.write_number(row, 7, qty, right)
                worksheet.write_number(row, 8, ld_amount if delay_days > 0 else 0, money)
                warehouse = picking.picking_type_id.warehouse_id.name or ''
                worksheet.write(row, 9, warehouse, center)

                total_qty += qty
                total_ld += ld_amount
                row += 1

        worksheet.write(row, 6, "Sub-Total", bold)
        worksheet.write_number(row, 7, total_qty, bold)
        worksheet.write_number(row, 8, total_ld, money)
