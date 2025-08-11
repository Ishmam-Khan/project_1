from odoo import models


class MainStockReportXlsx(models.AbstractModel):
    _name = 'report.inventory_report.main_stock_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs.get_detailed_report_data()
        company = self.env.user.company_id

        company_header_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#ff18af', 'border': 1, 'text_wrap': True
        })

        company_address_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#85c9f2', 'border': 1, 'text_wrap': True
        })

        report_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#85f2ef', 'border': 1, 'text_wrap': True
        })

        center_format = workbook.add_format(
            {'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#82c5ed'})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#82c5ed'})
        total_row_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'center', 'bg_color': '#85f2ef'})
        final_row_number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#85f2ef'})

        worksheet = workbook.add_worksheet("Stock Report")

        worksheet.merge_range(0, 0, 0, 5, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 5, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 5, "Stock Report", report_format)
        worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        worksheet.write(3, 5, f"To: {docs[0].to_date}", bold_format)
        headers = [
            "Product Name", "UoM", "Opening Quantity", "Total Incoming",
            "Total Outgoing", "Closing Stock"
        ]

        row = 5
        for col, header in enumerate(headers):
            worksheet.write(row, col, header, report_format)

        row += 1

        for product in report_data['report_data']:
            worksheet.write(row, 0, product['name'], center_format)
            worksheet.write(row, 1, product['product_uom'], center_format)
            worksheet.write(row, 2, product['opening_qty'], number_format)
            worksheet.write(row, 3, product['total_incoming'], number_format)
            worksheet.write(row, 4, product['total_outgoing'], number_format)
            worksheet.write(row, 5, product['closing_qty'], number_format)
            row += 1

        worksheet.set_column(0, 0, 20)
        worksheet.set_column(1, 5, 15)

        worksheet.write(row, 0, "Total", total_row_format)
        worksheet.write(row, 1, "", total_row_format)
        worksheet.write(row, 2, sum([prod['opening_qty'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 3, sum([prod['total_incoming'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 4,
                        sum([prod['total_outgoing'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 5, sum([prod['closing_qty'] for prod in report_data['report_data']]),
                        final_row_number_format)
