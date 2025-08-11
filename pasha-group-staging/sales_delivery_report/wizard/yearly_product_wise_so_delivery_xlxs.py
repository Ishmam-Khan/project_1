from odoo import models
from collections import defaultdict

class ProductYearlyDeliveryReportXLSX(models.AbstractModel):
    _name = 'report.sales_delivery_report.yearly_so_delivery_xlsx'
    _description = 'Product wise Delivery xlxs reports'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, wizard):
        report_data = data['report_data']
        company = data['company']

        worksheet = workbook.add_worksheet("Yearly Delivery Report")
        ongoing_worksheet_2 = workbook.add_worksheet("Ongoing Project")
        summary_worksheet_3 = workbook.add_worksheet("Summary Project")

        title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter'})
        company_title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#FF474C'})
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'text_wrap': True, 'bg_color': 'cyan'})
        center_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'border': 1})
        number_format = workbook.add_format({
            'align': 'right', 'valign': 'vcenter', 'border': 1})
        total_format = workbook.add_format({
            'bold': True, 'align': 'right', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#dff0d8'})

        worksheet.set_column(0, 0, 10)  # Year
        worksheet.set_column(1, 1, 30)  # Product
        worksheet.set_column(2, 2, 30)  # Project
        worksheet.set_column(3, 4, 20)  # Contract + Last Delivery
        worksheet.set_column(5, 8, 20)  # Quantity columns

        worksheet.merge_range(0, 0, 0, 8, company, company_title_format)
        worksheet.merge_range(1, 0, 1, 8, "Completed Project's Delivery Report", title_format)
        headers = [
            'Year', 'Product Name', 'Project Name', 'Contract Date',
            'Last Date of Delivery as Per Contract',
            'Contract Qty', 'Inspection Completed', 'Delivered', 'Remaining Qty for Delivery'
        ]
        for col, header in enumerate(headers):
            worksheet.write(3, col, header, header_format)
        worksheet.set_row(0, 25)
        worksheet.set_row(1, 25)
        worksheet.set_row(2, 18)
        worksheet.set_row(3, 28)

        row = 4
        total_contract = total_delivered = total_remaining = total_inspection_completed = 0

        for year, product_map in report_data.items():
            for product_name, project_lines in product_map.items():
                line_count = len(project_lines)
                start_row = row

                for line in project_lines:
                    # Columns with no merge
                    worksheet.write(row, 2, line['project_name'], center_format)
                    worksheet.write(row, 3, line['contract_date'], center_format)
                    worksheet.write(row, 4, line['last_delivery_date'], center_format)
                    worksheet.write(row, 5, line['contract_qty'], number_format)
                    worksheet.write(row, 6, line['inspection_completed'], number_format)
                    worksheet.write(row, 7, line['delivered'], number_format)
                    worksheet.write(row, 8, line['remaining_qty'], number_format)

                    total_contract += line['contract_qty']
                    total_inspection_completed += line['inspection_completed']
                    total_delivered += line['delivered']
                    total_remaining += line['remaining_qty']

                    worksheet.set_row(row, 18)
                    row += 1

                if line_count > 1:
                    worksheet.merge_range(start_row, 0, start_row + line_count - 1, 0, year, center_format)
                    worksheet.merge_range(start_row, 1, start_row + line_count - 1, 1, product_name, center_format)
                else:
                    worksheet.write(start_row, 0, year, center_format)
                    worksheet.write(start_row, 1, product_name, center_format)


        worksheet.write(row, 0, 'Total', total_format)
        worksheet.merge_range(row, 1, row, 4, '', total_format)
        worksheet.write(row, 5, total_contract, total_format)
        worksheet.write(row, 6, total_inspection_completed, total_format)
        worksheet.write(row, 7, total_delivered, total_format)
        worksheet.write(row, 8, total_remaining, total_format)

        ### ongoing worksheet data and arrangements
        ongoing_worksheet_2.set_column(0, 0, 30)  # Product
        ongoing_worksheet_2.set_column(1, 1, 30)  # Project
        ongoing_worksheet_2.set_column(2, 3, 20)  # Contract + Last Delivery
        ongoing_worksheet_2.set_column(4, 7, 20)  # Quantity columns

        ongoing_worksheet_2.merge_range(0, 0, 0, 8, company, company_title_format)
        ongoing_worksheet_2.merge_range(1, 0, 1, 8, "Ongoing Project's Delivery Report", title_format)

        ongoing_worksheet_2_headers = [
            'Product Name', 'Project Name', 'Contract Date',
            'Last Date of Delivery as Per Contract',
            'Contract Qty', 'Inspection Completed', 'Delivered', 'Remaining Qty for Delivery'
        ]

        for col, header in enumerate(ongoing_worksheet_2_headers):
            ongoing_worksheet_2.write(3, col, header, header_format)
        ongoing_worksheet_2.set_row(0, 25)
        ongoing_worksheet_2.set_row(1, 25)
        ongoing_worksheet_2.set_row(2, 25)
        ongoing_worksheet_2.set_row(3, 28)

        ongoing_row = 4
        ongoing_total_contract = ongoing_total_delivered = ongoing_total_remaining = 0

        for year, product_map in report_data.items():
            for product_name, project_lines in product_map.items():
                # Filter lines with remaining delivery qty
                filtered_lines = [line for line in project_lines if line['remaining_qty'] > 0 and  line['contract_qty'] > 0]

                if not filtered_lines:
                    continue  # Skip this group if no line has remaining qty

                line_count = len(filtered_lines)
                start_row = ongoing_row

                for line in filtered_lines:
                    ongoing_worksheet_2.write(ongoing_row, 1, line['project_name'], center_format)
                    ongoing_worksheet_2.write(ongoing_row, 2, line['contract_date'], center_format)
                    ongoing_worksheet_2.write(ongoing_row, 3, line['last_delivery_date'], center_format)
                    ongoing_worksheet_2.write(ongoing_row, 4, line['contract_qty'], number_format)
                    ongoing_worksheet_2.write(ongoing_row, 5, line['inspection_completed'], number_format)
                    ongoing_worksheet_2.write(ongoing_row, 6, line['delivered'], number_format)
                    ongoing_worksheet_2.write(ongoing_row, 7, line['remaining_qty'], number_format)

                    ongoing_total_contract += line['contract_qty']
                    ongoing_total_delivered += line['delivered']
                    ongoing_total_remaining += line['remaining_qty']

                    ongoing_worksheet_2.set_row(ongoing_row, 18)
                    ongoing_row += 1

                # Merge Year and Product cells after filtering
                if line_count > 1:
                    ongoing_worksheet_2.merge_range(start_row, 0, start_row + line_count - 1, 0, product_name, center_format)
                    # ongoing_worksheet_2.merge_range(start_row, 1, start_row + line_count - 1, 1, product_name, center_format)
                else:
                    ongoing_worksheet_2.write(start_row, 0, product_name, center_format)
                    # ongoing_worksheet_2.write(start_row, 1, product_name, center_format)


        ### summary worksheet data and arrangements
        summary_worksheet_3.set_column(0, 0, 30)  # Product
        summary_worksheet_3.set_column(1, 1, 30)  # Project
        summary_worksheet_3.set_column(2, 3, 20)  # Contract + Last Delivery
        summary_worksheet_3.set_column(4, 7, 20)  # Quantity columns

        summary_worksheet_3.merge_range(0, 0, 0, 8, company, company_title_format)
        summary_worksheet_3.merge_range(1, 0, 1, 8, "Summary Project's Delivery Report", title_format)

        summary_worksheet_3_headers = [
            'Product Name', 'Project Name', 'Contract Date',
            'Last Date of Delivery as Per Contract',
            'Contract Qty', 'Inspection Completed', 'Delivered', 'Remaining Qty for Delivery'
        ]

        for col, header in enumerate(summary_worksheet_3_headers):
            summary_worksheet_3.write(3, col, header, header_format)
        summary_worksheet_3.set_row(0, 25)
        summary_worksheet_3.set_row(1, 25)
        summary_worksheet_3.set_row(2, 25)
        summary_worksheet_3.set_row(3, 28)

        summary_row = 4
        summary_total_contract = summary_total_delivered = summary_total_remaining = summary_total_inspection_completed = 0
        summary_row_total_contract = summary_row_total_delivered = summary_row_total_remaining =  summary_row_total_inspected= 0

        for year, product_map in report_data.items():
            for product_name, project_lines in product_map.items():
                # Filter lines with remaining delivery qty
                filtered_lines = [line for line in project_lines if
                                  line['remaining_qty'] > 0 and line['contract_qty'] > 0]

                if not filtered_lines:
                    continue  # Skip this group if no line has remaining qty

                line_count = len(filtered_lines)
                start_row = summary_row

                for line in filtered_lines:
                    summary_total_contract = total_contract + line['contract_qty']
                    summary_total_delivered = total_delivered + line['delivered']
                    summary_total_inspection_completed = total_inspection_completed + line['inspection_completed']
                    summary_total_remaining = total_remaining + line['remaining_qty']

                    summary_worksheet_3.write(summary_row, 1, '', center_format)
                    summary_worksheet_3.write(summary_row, 2, '', center_format)
                    summary_worksheet_3.write(summary_row, 3, '', center_format)
                    summary_worksheet_3.write(summary_row, 4, summary_total_contract, number_format)
                    summary_worksheet_3.write(summary_row, 5, summary_total_delivered, number_format)
                    summary_worksheet_3.write(summary_row, 6, summary_total_inspection_completed, number_format)
                    summary_worksheet_3.write(summary_row, 7, summary_total_remaining, number_format)

                    summary_row_total_contract += summary_total_contract
                    summary_row_total_delivered += summary_total_delivered
                    summary_row_total_inspected += summary_total_inspection_completed
                    summary_row_total_remaining += summary_total_remaining

                    summary_worksheet_3.set_row(summary_row, 18)
                    summary_row += 1

                # Merge Year and Product cells after filtering
                if line_count > 1:
                    summary_worksheet_3.merge_range(start_row, 0, start_row + line_count - 1, 0, product_name,
                                                    center_format)
                else:
                    summary_worksheet_3.write(start_row, 0, product_name, center_format)

        summary_worksheet_3.write(summary_row, 0, 'Total', total_format)
        summary_worksheet_3.merge_range(summary_row, 1, summary_row, 3, '', total_format)
        summary_worksheet_3.write(summary_row, 4, summary_row_total_contract, total_format)
        summary_worksheet_3.write(summary_row, 5, summary_row_total_delivered, total_format)
        summary_worksheet_3.write(summary_row, 6, summary_row_total_inspected, total_format)
        summary_worksheet_3.write(summary_row, 7, summary_row_total_remaining, total_format)

