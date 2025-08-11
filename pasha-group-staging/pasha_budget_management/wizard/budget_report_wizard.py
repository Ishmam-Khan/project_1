from odoo import models, fields, api
from odoo.exceptions import UserError
from io import BytesIO
import base64
from collections import defaultdict
from datetime import datetime
import xlsxwriter

class BudgetedReportWizard(models.TransientModel):
    _name = 'budgeted.report.wizard'
    _description = 'Budgeted Report Wizard'

    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
        required=True
    )
    project_id = fields.Many2one(
        'project.project',
        domain="[('company_id', '=', company_id)]"
    )
    budget_id = fields.Many2one(
        'budget.management',
        domain="[('company_id', '=', company_id)]",
        required=True
    )

    def action_generate_excel_report(self):
        self.ensure_one()

        if not self.budget_id:
            raise UserError("Please select a Budget.")

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Budgeted Report')

        # Formats
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#DDEBF7',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })
        cell_format = workbook.add_format({'border': 1})
        sn_format = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})

        money_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        qty_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        title_format = workbook.add_format({'bold': True})
        group_header_format = workbook.add_format({'bold': True, 'font_color': 'black'})
        total_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'num_format': '#,##0.00',

        })
        total_qty_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'num_format': '#,##0.00'
        })
        total_label_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })

        # Column Widths
        sheet.set_column('A:A', 8)  # SL. NO.
        sheet.set_column('B:B', 30)  # Product
        for col_letter in ['C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R']:
            sheet.set_column(f'{col_letter}:{col_letter}', 15)

        # Header Info
        budget = self.budget_id
        sheet.merge_range('A1:B1', 'Company Name:', title_format)
        sheet.merge_range('C1:D1', budget.company_id.display_name or '', cell_format)

        sheet.merge_range('A2:B2', 'Project Name:', title_format)
        sheet.merge_range('C2:D2', budget.project_id.display_name or '', cell_format)

        sheet.merge_range('A3:B3', 'Package Name:', title_format)
        sheet.merge_range('C3:D3', budget.name or '', cell_format)

        sheet.merge_range('A4:B4', 'Contract Date:', title_format)
        contract_date = budget.project_id.date_start.strftime('%d-%m-%Y') if budget.project_id.date_start else ''
        sheet.merge_range('C4:D4', contract_date, cell_format)

        sheet.merge_range('A5:B5', 'Last Date Of Delivery (100%):', title_format)
        delivery_date = budget.project_id.date.strftime('%d-%m-%Y') if budget.project_id.date else ''
        sheet.merge_range('C5:D5', delivery_date, cell_format)

        current_row = 7
        all_months = set()

        # === MATERIAL CONSUMPTION ===
        material_lines = self.budget_id.material_consumption_line_ids
        if self.project_id:
            material_lines = material_lines.filtered(lambda l: l.budget_id.project_id.id == self.project_id.id)

        grouped_material = defaultdict(list)
        for line in material_lines:
            grouped_material[line.item_origin].append(line)

        material_data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {'qty': 0.0, 'amount': 0.0})))
        for item_origin, lines in grouped_material.items():
            for line in lines:
                if not line.from_date or not line.to_date:
                    continue
                product_name = line.product_id.display_name.strip() if line.product_id else 'Unknown Product'
                current = line.from_date.replace(day=1)
                end = line.to_date.replace(day=1)
                while current <= end:
                    month_label = current.strftime('%b-%Y')
                    material_data[item_origin][product_name][month_label]['qty'] += line.quantity
                    material_data[item_origin][product_name][month_label]['amount'] += line.subtotal
                    all_months.add(month_label)
                    if current.month == 12:
                        current = current.replace(year=current.year + 1, month=1)
                    else:
                        current = current.replace(month=current.month + 1)

        # === OTHER COSTS ===
        cost_lines = self.budget_id.other_cost_budgeted_line_ids
        if self.project_id:
            cost_lines = cost_lines.filtered(lambda l: l.budget_id.project_id.id == self.project_id.id)

        grouped_costs = defaultdict(list)
        for line in cost_lines:
            grouped_costs[line.cost_type].append(line)

        cost_data = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        for cost_type, lines in grouped_costs.items():
            for line in lines:
                if not line.date_from or not line.date_to:
                    continue
                product_name = line.product_id.display_name.strip() if line.product_id else 'Unknown Product'
                current = line.date_from.replace(day=1)
                end = line.date_to.replace(day=1)
                while current <= end:
                    month_label = current.strftime('%b-%Y')
                    cost_data[cost_type][product_name][month_label] += line.subtotal
                    all_months.add(month_label)
                    if current.month == 12:
                        current = current.replace(year=current.year + 1, month=1)
                    else:
                        current = current.replace(month=current.month + 1)

        if not all_months:
            raise UserError("No budgeted lines with dates found.")

        sorted_months = sorted(all_months, key=lambda x: datetime.strptime(x, '%b-%Y'))

        # === MATERIAL TABLES ===
        for item_origin, products in material_data.items():
            sheet.write(current_row, 0, f"{item_origin.capitalize() or 'Undefined'} Materials Cost Budget", group_header_format)
            current_row += 1

            # Multi-level Header
            sheet.merge_range(current_row, 0, current_row + 1, 0, 'SL. NO.', header_format)
            sheet.merge_range(current_row, 1, current_row + 1, 1, 'Material Name', header_format)
            for idx, month in enumerate(sorted_months):
                start_col = 2 + idx * 2
                end_col = start_col + 1
                sheet.merge_range(current_row, start_col, current_row, end_col, month, header_format)
            total_qty_col = 2 + len(sorted_months) * 2
            total_amt_col = total_qty_col + 1
            sheet.merge_range(current_row, total_qty_col, current_row + 1, total_qty_col, 'Total Qty', header_format)
            sheet.merge_range(current_row, total_amt_col, current_row + 1, total_amt_col, 'Total Amt', header_format)

            # Second header row
            current_row += 1
            for idx, month in enumerate(sorted_months):
                start_col = 2 + idx * 2
                sheet.write(current_row, start_col, 'Qty', header_format)
                sheet.write(current_row, start_col + 1, 'Amount', header_format)

            current_row += 1

            monthly_totals = defaultdict(lambda: {'qty': 0.0, 'amount': 0.0})
            grand_qty = 0.0
            grand_amt = 0.0
            sl_no = 1

            for product, months in products.items():
                row_qty = 0.0
                row_amt = 0.0
                sheet.write(current_row, 0, sl_no, sn_format)
                sheet.write(current_row, 1, product, cell_format)
                for idx, month in enumerate(sorted_months):
                    qty = months[month]['qty']
                    amt = months[month]['amount']
                    sheet.write(current_row, 2 + idx * 2, qty, qty_format)
                    sheet.write(current_row, 3 + idx * 2, amt, money_format)
                    monthly_totals[month]['qty'] += qty
                    monthly_totals[month]['amount'] += amt
                    row_qty += qty
                    row_amt += amt
                sheet.write(current_row, total_qty_col, row_qty, qty_format)
                sheet.write(current_row, total_amt_col, row_amt, money_format)
                grand_qty += row_qty
                grand_amt += row_amt
                current_row += 1
                sl_no += 1

            # Totals row
            sheet.write(current_row, 0, '', total_label_format)
            sheet.write(current_row, 1, 'TOTAL', total_label_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, 2 + idx * 2, monthly_totals[month]['qty'], total_qty_format)
                sheet.write(current_row, 3 + idx * 2, monthly_totals[month]['amount'], total_format)
            sheet.write(current_row, total_qty_col, grand_qty, total_qty_format)
            sheet.write(current_row, total_amt_col, grand_amt, total_format)
            current_row += 2

        # === COST TABLES ===
        for cost_type, products in cost_data.items():
            cost_type_name = cost_type.name if cost_type and hasattr(cost_type, 'name') else 'Undefined'
            sheet.write(current_row, 0, f"{cost_type_name} Budget", group_header_format)
            current_row += 1

            sheet.write(current_row, 0, 'SL. NO.', header_format)
            sheet.write(current_row, 1, 'Particulars', header_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, 2 + idx, month, header_format)
            sheet.write(current_row, 2 + len(sorted_months), 'Total', header_format)
            current_row += 1

            monthly_totals = defaultdict(float)
            grand_total = 0.0
            sl_no = 1

            for product, months in products.items():
                row_total = 0.0
                sheet.write(current_row, 0, sl_no, sn_format)
                sheet.write(current_row, 1, product, cell_format)
                for idx, month in enumerate(sorted_months):
                    val = months[month]
                    sheet.write(current_row, 2 + idx, val, money_format)
                    monthly_totals[month] += val
                    row_total += val
                sheet.write(current_row, 2 + len(sorted_months), row_total, money_format)
                grand_total += row_total
                current_row += 1
                sl_no += 1

            # Totals row
            sheet.write(current_row, 0, '', total_label_format)
            sheet.write(current_row, 1, 'TOTAL', total_label_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, 2 + idx, monthly_totals[month], total_format)
            sheet.write(current_row, 2 + len(sorted_months), grand_total, total_format)
            current_row += 2

        workbook.close()
        output.seek(0)

        report_name = f"Budgeted_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': report_name,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': 'budgeted.report.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def action_generate_budget_actual_report(self):
        self.ensure_one()

        if not self.budget_id:
            raise UserError("Please select a Budget.")
        if not self.project_id:
            raise UserError("Please select a Project.")

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        # Get common formats
        formats = self._get_common_formats(workbook)

        # === BUDGET SHEET ===
        budget_sheet = workbook.add_worksheet('Budget')
        self._set_common_column_widths(budget_sheet)
        self._write_common_header(budget_sheet, formats, self.budget_id)

        # Get budget data
        budget_data = self._get_budget_data()

        # Write budget tables
        current_row = 7
        current_row = self._write_material_table(budget_sheet, current_row, formats, budget_data, "Cost Budget")
        current_row = self._write_cost_table(budget_sheet, current_row, formats, budget_data, "Budget")

        # === ACTUAL COMPARISON SHEET ===
        compare_sheet = workbook.add_worksheet('Budget vs Actual')
        self._set_common_column_widths(compare_sheet)
        self._write_common_header(compare_sheet, formats, actual=True)

        # Get actual data
        actual_data = self._get_actual_data()

        # Combine all months from both datasets
        all_months = sorted(
            set(budget_data['sorted_months']) | set(actual_data['sorted_months']),
            key=lambda x: datetime.strptime(x, '%b-%Y')
        )

        current_row = 5

        # === MATERIAL COMPARISON TABLES ===
        # Group materials by origin first
        material_by_origin = defaultdict(list)

        # Add budgeted items
        for item_origin, products in budget_data['material_data'].items():
            for product in products:
                if product not in material_by_origin[item_origin]:
                    material_by_origin[item_origin].append(product)

        # Add actual items that might not be in budget
        for item_origin, products in actual_data['material_data'].items():
            for product in products:
                if product not in material_by_origin[item_origin]:
                    material_by_origin[item_origin].append(product)

        for item_origin, products in material_by_origin.items():
            # Header
            compare_sheet.write(current_row, 0,
                                f"{item_origin.capitalize()} Materials Budget vs Actual",
                                formats['group_header_format'])
            current_row += 1

            # Column headers
            compare_sheet.merge_range(current_row, 0, current_row + 1, 0, 'SL. NO.', formats['header_format'])
            compare_sheet.merge_range(current_row, 1, current_row + 1, 1, 'Material Name', formats['header_format'])

            # Month headers
            for idx, month in enumerate(all_months):
                start_col = 2 + idx * 4
                compare_sheet.merge_range(current_row, start_col, current_row, start_col + 3, month,
                                          formats['header_format'])
                compare_sheet.write(current_row + 1, start_col, 'Budget Qty', formats['header_format'])
                compare_sheet.write(current_row + 1, start_col + 1, 'Budget Amt', formats['header_format'])
                compare_sheet.write(current_row + 1, start_col + 2, 'Actual Qty', formats['header_format'])
                compare_sheet.write(current_row + 1, start_col + 3, 'Actual Amt', formats['header_format'])

            current_row += 2

            # Initialize totals
            monthly_totals = {
                month: {
                    'budget_qty': 0.0,
                    'budget_amt': 0.0,
                    'actual_qty': 0.0,
                    'actual_amt': 0.0
                } for month in all_months
            }

            sl_no = 1
            for product in sorted(products):
                compare_sheet.write(current_row, 0, sl_no, formats['sn_format'])
                compare_sheet.write(current_row, 1, product, formats['cell_format'])

                for idx, month in enumerate(all_months):
                    start_col = 2 + idx * 4

                    # Budget values
                    budget_qty = budget_data['material_data'].get(item_origin, {}).get(product, {}).get(month, {}).get(
                        'qty', 0.0)
                    budget_amt = budget_data['material_data'].get(item_origin, {}).get(product, {}).get(month, {}).get(
                        'amount', 0.0)

                    # Actual values
                    actual_qty = actual_data['material_data'].get(item_origin, {}).get(product, {}).get(month, {}).get(
                        'qty', 0.0)
                    actual_amt = actual_data['material_data'].get(item_origin, {}).get(product, {}).get(month, {}).get(
                        'amount', 0.0)

                    compare_sheet.write(current_row, start_col, budget_qty, formats['qty_format'])
                    compare_sheet.write(current_row, start_col + 1, budget_amt, formats['money_format'])
                    compare_sheet.write(current_row, start_col + 2, actual_qty, formats['qty_format'])
                    compare_sheet.write(current_row, start_col + 3, actual_amt, formats['money_format'])

                    # Update totals
                    monthly_totals[month]['budget_qty'] += budget_qty
                    monthly_totals[month]['budget_amt'] += budget_amt
                    monthly_totals[month]['actual_qty'] += actual_qty
                    monthly_totals[month]['actual_amt'] += actual_amt

                current_row += 1
                sl_no += 1

            # Add totals row
            compare_sheet.write(current_row, 0, '', formats['total_label_format'])
            compare_sheet.write(current_row, 1, 'TOTAL', formats['total_label_format'])
            for idx, month in enumerate(all_months):
                start_col = 2 + idx * 4
                compare_sheet.write(current_row, start_col, monthly_totals[month]['budget_qty'],
                                    formats['total_qty_format'])
                compare_sheet.write(current_row, start_col + 1, monthly_totals[month]['budget_amt'],
                                    formats['total_format'])
                compare_sheet.write(current_row, start_col + 2, monthly_totals[month]['actual_qty'],
                                    formats['total_qty_format'])
                compare_sheet.write(current_row, start_col + 3, monthly_totals[month]['actual_amt'],
                                    formats['total_format'])

            current_row += 2

        # === COST COMPARISON TABLES ===
        # Prepare combined data for cost comparison
        cost_comparison_data = {
            'cost_data': budget_data['cost_data'],
            'actual_cost_data': actual_data['cost_data'],
            'sorted_months': all_months
        }

        # Write cost comparison table with merged month headers
        current_row = self._write_cost_table(
            compare_sheet,
            current_row,
            formats,
            cost_comparison_data,
            "Budget vs Actual",
            is_comparison=True
        )

        workbook.close()
        output.seek(0)

        report_name = f"Budget_vs_Actual_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': report_name,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': 'budgeted.report.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def _get_common_formats(self, workbook):
        """Return common Excel formats for both sheets"""
        return {
            'header_format': workbook.add_format({
                'bold': True,
                'bg_color': '#DDEBF7',
                'border': 1,
                'align': 'center',
                'valign': 'vcenter'
            }),
            'cell_format': workbook.add_format({'border': 1}),
            'sn_format': workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'}),
            'money_format': workbook.add_format({'num_format': '#,##0.00', 'border': 1}),
            'qty_format': workbook.add_format({'num_format': '#,##0.00', 'border': 1}),
            'title_format': workbook.add_format({'bold': True}),
            'group_header_format': workbook.add_format({'bold': True, 'font_color': 'black'}),
            'total_format': workbook.add_format({
                'bold': True,
                'bg_color': '#FCE4D6',
                'border': 1,
                'num_format': '#,##0.00',
            }),
            'total_qty_format': workbook.add_format({
                'bold': True,
                'bg_color': '#FCE4D6',
                'border': 1,
                'num_format': '#,##0.00'
            }),
            'total_label_format': workbook.add_format({
                'bold': True,
                'bg_color': '#FCE4D6',
                'border': 1,
                'align': 'center',
                'valign': 'vcenter'
            })
        }

    def _set_common_column_widths(self, sheet):
        """Set common column widths for both sheets"""
        sheet.set_column('A:A', 8)  # SL. NO.
        sheet.set_column('B:B', 30)  # Product
        for col_letter in ['C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R']:
            sheet.set_column(f'{col_letter}:{col_letter}', 15)

    def _write_common_header(self, sheet, formats, budget=None, actual=False):
        """Write common header information for both sheets"""
        title_format = formats['title_format']
        cell_format = formats['cell_format']

        if actual:
            sheet.merge_range('A1:B1', 'Company Name:', title_format)
            sheet.merge_range('C1:D1', self.company_id.display_name or '', cell_format)
            sheet.merge_range('A2:B2', 'Project Name:', title_format)
            sheet.merge_range('C2:D2', self.project_id.display_name or '', cell_format)
            sheet.merge_range('A3:B3', 'Budget Name:', title_format)
            sheet.merge_range('C3:D3', self.budget_id.name or '', cell_format)
        else:
            sheet.merge_range('A1:B1', 'Company Name:', title_format)
            sheet.merge_range('C1:D1', budget.company_id.display_name or '', cell_format)
            sheet.merge_range('A2:B2', 'Project Name:', title_format)
            sheet.merge_range('C2:D2', budget.project_id.display_name or '', cell_format)
            sheet.merge_range('A3:B3', 'Package Name:', title_format)
            sheet.merge_range('C3:D3', budget.name or '', cell_format)
            sheet.merge_range('A4:B4', 'Contract Date:', title_format)
            contract_date = budget.project_id.date_start.strftime('%d-%m-%Y') if budget.project_id.date_start else ''
            sheet.merge_range('C4:D4', contract_date, cell_format)
            sheet.merge_range('A5:B5', 'Last Date Of Delivery (100%):', title_format)
            delivery_date = budget.project_id.date.strftime('%d-%m-%Y') if budget.project_id.date else ''
            sheet.merge_range('C5:D5', delivery_date, cell_format)

    def _get_budget_data(self):
        """Get budgeted data from material consumption and other cost lines"""
        material_lines = self.budget_id.material_consumption_line_ids
        if self.project_id:
            material_lines = material_lines.filtered(lambda l: l.budget_id.project_id.id == self.project_id.id)

        # Group material lines by origin
        material_data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {'qty': 0.0, 'amount': 0.0})))
        all_months = set()

        for line in material_lines:
            if not line.from_date or not line.to_date:
                continue
            product_name = line.product_id.display_name.strip() if line.product_id else 'Unknown Product'
            current = line.from_date.replace(day=1)
            end = line.to_date.replace(day=1)
            while current <= end:
                month_label = current.strftime('%b-%Y')
                material_data[line.item_origin][product_name][month_label]['qty'] += line.quantity
                material_data[line.item_origin][product_name][month_label]['amount'] += line.subtotal
                all_months.add(month_label)
                if current.month == 12:
                    current = current.replace(year=current.year + 1, month=1)
                else:
                    current = current.replace(month=current.month + 1)

        # Process other cost lines
        cost_lines = self.budget_id.other_cost_budgeted_line_ids
        if self.project_id:
            cost_lines = cost_lines.filtered(lambda l: l.budget_id.project_id.id == self.project_id.id)

        cost_data = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        for line in cost_lines:
            if not line.date_from or not line.date_to:
                continue
            product_name = line.product_id.display_name.strip() if line.product_id else line.cost_type.name
            current = line.date_from.replace(day=1)
            end = line.date_to.replace(day=1)
            while current <= end:
                month_label = current.strftime('%b-%Y')
                cost_data[line.cost_type][product_name][month_label] += line.subtotal
                all_months.add(month_label)
                if current.month == 12:
                    current = current.replace(year=current.year + 1, month=1)
                else:
                    current = current.replace(month=current.month + 1)

        if not all_months:
            raise UserError("No budgeted lines with dates found.")

        sorted_months = sorted(all_months, key=lambda x: datetime.strptime(x, '%b-%Y'))

        return {
            'material_data': material_data,
            'cost_data': cost_data,
            'sorted_months': sorted_months
        }

    def _get_actual_data(self):
        """Get accurate actual data with proper grouping"""
        all_months = set()

        # Initialize data structures
        material_data = defaultdict(
            lambda: defaultdict(
                lambda: defaultdict(
                    lambda: {'qty': 0.0, 'amount': 0.0}
                )
            )
        )
        cost_data = defaultdict(
            lambda: defaultdict(
                lambda: defaultdict(float)
            )
        )

        # === ACCURATE MATERIAL COSTS ===
        # Get all manufacturing orders for the project
        mos = self.env['mrp.production'].search([
            ('project_id', '=', self.project_id.id),
            ('state', '=', 'done')
        ])

        # Get all stock moves for raw materials in these MOs
        move_lines = self.env['stock.move'].search([
            ('raw_material_production_id', 'in', mos.ids),
            ('state', '=', 'done'),
            ('scrapped', '=', False)
        ])

        for move in move_lines:
            if not move.date:
                continue

            month_label = move.date.strftime('%b-%Y')
            product_name = move.product_id.display_name
            item_origin = move.product_id.item_origin or 'local'

            # Calculate actual consumption using the same logic as _prepare_cost_vs_actual_data
            actual_qty = move.quantity
            unit_cost = move.product_id.uom_id._compute_price(
                move.product_id.standard_price,
                move.product_uom
            )
            actual_amount = unit_cost * actual_qty

            material_data[item_origin][product_name][month_label]['qty'] += actual_qty
            material_data[item_origin][product_name][month_label]['amount'] += actual_amount
            all_months.add(month_label)

        # === PROPERLY GROUPED OTHER COSTS ===
        AnalyticLine = self.env['account.analytic.line']

        # Get all unique cost types from budget
        cost_types = {line.cost_type for line in self.budget_id.other_cost_budgeted_line_ids if line.cost_type}

        for cost_type in cost_types:
            # Get all budget lines for this cost type
            budget_lines = self.budget_id.other_cost_budgeted_line_ids.filtered(
                lambda l: l.cost_type.id == cost_type.id
            )

            for line in budget_lines:
                if not line.date_from or not line.date_to:
                    continue

                product_name = line.product_id.display_name if line.product_id else line.name

                # Get actual costs from analytic lines
                domain = [
                    ('account_id', '=', self.project_id.account_id.id),
                    ('general_account_id', '=', line.account_id.id),
                    ('date', '>=', line.date_from),
                    ('date', '<=', line.date_to),
                ]
                analytic_lines = AnalyticLine.search(domain)

                for analytic_line in analytic_lines:
                    month_label = analytic_line.date.strftime('%b-%Y')
                    cost_data[cost_type][product_name][month_label] += abs(analytic_line.amount)
                    all_months.add(month_label)

        if not all_months:
            raise UserError("No actual costs found for the selected project.")

        return {
            'material_data': material_data,
            'cost_data': cost_data,
            'sorted_months': sorted(all_months, key=lambda x: datetime.strptime(x, '%b-%Y'))
        }

    def _write_material_table(self, sheet, current_row, formats, data, title_prefix):
        """Write material consumption table to sheet"""
        material_data = data['material_data']
        sorted_months = data['sorted_months']

        header_format = formats['header_format']
        group_header_format = formats['group_header_format']
        cell_format = formats['cell_format']
        sn_format = formats['sn_format']
        qty_format = formats['qty_format']
        money_format = formats['money_format']
        total_label_format = formats['total_label_format']
        total_qty_format = formats['total_qty_format']
        total_format = formats['total_format']

        for item_origin, products in material_data.items():
            sheet.write(current_row, 0, f"{item_origin.capitalize()} Materials {title_prefix}", group_header_format)
            current_row += 1

            # Multi-level Header
            sheet.merge_range(current_row, 0, current_row + 1, 0, 'SL. NO.', header_format)
            sheet.merge_range(current_row, 1, current_row + 1, 1, 'Material Name', header_format)
            for idx, month in enumerate(sorted_months):
                start_col = 2 + idx * 2
                end_col = start_col + 1
                sheet.merge_range(current_row, start_col, current_row, end_col, month, header_format)
            total_qty_col = 2 + len(sorted_months) * 2
            total_amt_col = total_qty_col + 1
            sheet.merge_range(current_row, total_qty_col, current_row + 1, total_qty_col, 'Total Qty', header_format)
            sheet.merge_range(current_row, total_amt_col, current_row + 1, total_amt_col, 'Total Amt', header_format)

            # Second header row
            current_row += 1
            for idx, month in enumerate(sorted_months):
                start_col = 2 + idx * 2
                sheet.write(current_row, start_col, 'Qty', header_format)
                sheet.write(current_row, start_col + 1, 'Amount', header_format)

            current_row += 1

            monthly_totals = defaultdict(lambda: {'qty': 0.0, 'amount': 0.0})
            grand_qty = 0.0
            grand_amt = 0.0
            sl_no = 1

            for product, months in products.items():
                row_qty = 0.0
                row_amt = 0.0
                sheet.write(current_row, 0, sl_no, sn_format)
                sheet.write(current_row, 1, product, cell_format)
                for idx, month in enumerate(sorted_months):
                    qty = months.get(month, {}).get('qty', 0.0)
                    amt = months.get(month, {}).get('amount', 0.0)
                    sheet.write(current_row, 2 + idx * 2, qty, qty_format)
                    sheet.write(current_row, 3 + idx * 2, amt, money_format)
                    monthly_totals[month]['qty'] += qty
                    monthly_totals[month]['amount'] += amt
                    row_qty += qty
                    row_amt += amt
                sheet.write(current_row, total_qty_col, row_qty, qty_format)
                sheet.write(current_row, total_amt_col, row_amt, money_format)
                grand_qty += row_qty
                grand_amt += row_amt
                current_row += 1
                sl_no += 1

            # Totals row
            sheet.write(current_row, 0, '', total_label_format)
            sheet.write(current_row, 1, 'TOTAL', total_label_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, 2 + idx * 2, monthly_totals[month]['qty'], total_qty_format)
                sheet.write(current_row, 3 + idx * 2, monthly_totals[month]['amount'], total_format)
            sheet.write(current_row, total_qty_col, grand_qty, total_qty_format)
            sheet.write(current_row, total_amt_col, grand_amt, total_format)
            current_row += 2

        return current_row

    def _write_cost_table(self, sheet, current_row, formats, data, title_prefix, is_comparison=False):
        """Write properly grouped cost tables"""
        cost_data = data.get('cost_data', {})
        actual_cost_data = data.get('actual_cost_data', {})
        sorted_months = data.get('sorted_months', [])

        for cost_type, products in cost_data.items():
            # Write table header
            sheet.write(current_row, 0, f"{cost_type.name} {title_prefix}", formats['group_header_format'])
            current_row += 1

            if is_comparison:
                # Comparison sheet format - merged month headers with budget/actual columns
                sheet.write(current_row, 0, 'SL. NO.', formats['header_format'])
                sheet.write(current_row, 1, 'Particulars', formats['header_format'])

                # Write merged month headers
                for idx, month in enumerate(sorted_months):
                    start_col = 2 + idx * 2
                    sheet.merge_range(current_row, start_col, current_row, start_col + 1, month,
                                      formats['header_format'])
                    sheet.write(current_row + 1, start_col, 'Budget', formats['header_format'])
                    sheet.write(current_row + 1, start_col + 1, 'Actual', formats['header_format'])

                # Write 'Total' header
                total_col = 2 + len(sorted_months) * 2
                sheet.merge_range(current_row, total_col, current_row + 1, total_col, 'Total', formats['header_format'])

                current_row += 2  # Move past the header rows
            else:
                # Budget sheet format - original single column per month
                sheet.write(current_row, 0, 'SL. NO.', formats['header_format'])
                sheet.write(current_row, 1, 'Particulars', formats['header_format'])
                for idx, month in enumerate(sorted_months):
                    sheet.write(current_row, 2 + idx, month, formats['header_format'])
                sheet.write(current_row, 2 + len(sorted_months), 'Total', formats['header_format'])
                current_row += 1

            # Initialize totals
            monthly_totals = defaultdict(lambda: {'budget': 0.0, 'actual': 0.0})
            grand_total = 0.0
            sl_no = 1

            # Write product rows
            for product, months in products.items():
                sheet.write(current_row, 0, sl_no, formats['sn_format'])
                sheet.write(current_row, 1, product, formats['cell_format'])

                row_total = 0.0

                if is_comparison:
                    # Comparison sheet - two columns per month (budget/actual)
                    for idx, month in enumerate(sorted_months):
                        start_col = 2 + idx * 2
                        budget_amt = months.get(month, 0.0)
                        actual_amt = actual_cost_data.get(cost_type, {}).get(product, {}).get(month, 0.0)

                        sheet.write(current_row, start_col, budget_amt, formats['money_format'])
                        sheet.write(current_row, start_col + 1, actual_amt, formats['money_format'])

                        monthly_totals[month]['budget'] += budget_amt
                        monthly_totals[month]['actual'] += actual_amt
                        row_total += budget_amt
                else:
                    # Budget sheet - single column per month
                    for idx, month in enumerate(sorted_months):
                        amount = months.get(month, 0.0)
                        sheet.write(current_row, 2 + idx, amount, formats['money_format'])
                        monthly_totals[month]['budget'] += amount
                        row_total += amount

                # Write row total
                total_col = 2 + len(sorted_months) * 2 if is_comparison else 2 + len(sorted_months)
                sheet.write(current_row, total_col, row_total, formats['money_format'])
                grand_total += row_total
                current_row += 1
                sl_no += 1

            # Add totals row
            sheet.write(current_row, 0, '', formats['total_label_format'])
            sheet.write(current_row, 1, 'TOTAL', formats['total_label_format'])

            if is_comparison:
                # Comparison sheet totals
                for idx, month in enumerate(sorted_months):
                    start_col = 2 + idx * 2
                    sheet.write(current_row, start_col, monthly_totals[month]['budget'], formats['total_format'])
                    sheet.write(current_row, start_col + 1, monthly_totals[month]['actual'], formats['total_format'])
            else:
                # Budget sheet totals
                for idx, month in enumerate(sorted_months):
                    sheet.write(current_row, 2 + idx, monthly_totals[month]['budget'], formats['total_format'])

            # Write grand total
            total_col = 2 + len(sorted_months) * 2 if is_comparison else 2 + len(sorted_months)
            sheet.write(current_row, total_col, grand_total, formats['total_format'])
            current_row += 2

        return current_row