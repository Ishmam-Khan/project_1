# -*- coding: utf-8 -*-
import io
import base64
import xlsxwriter
from calendar import month_name
from datetime import date, timedelta
from collections import defaultdict

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ManufacturingMonthlyPlanWizard(models.TransientModel):
    _name = 'manufacturing.monthly.plan.wizard'
    _description = 'Manufacturing Monthly Plan'

    from_date = fields.Date(string="From Date", required=True)
    to_date = fields.Date(string="To Date", required=True)

    def _prepare_manufacturing_monthly_plan_data(self):
        # Domain
        domain = [
            ('from_date', '>=', self.from_date),
            ('to_date', '<=', self.to_date)
        ]

        lines = self.env['so.production.planning.line'].search(domain, order='product_id')
        if not lines:
            raise UserError("No planning lines found in the selected date range.")

        return lines

    def generate_xlsx(self):
        data = self._prepare_manufacturing_monthly_plan_data()
        # Process the data to prepare the sheet data
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        self.generate_xlsx_report(workbook, data)

        workbook.close()
        output.seek(0)
        output.read()
        attachment_id = self.env['ir.attachment'].create([{
            'name': f"{_('Manufacturing Monthly Plan Report')}",
            'datas': base64.encodebytes(output.getvalue())
        }])
        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    def get_week_of_month(self, dt):
        """Return week number (1–4) in month for a date"""
        first_day = dt.replace(day=1)
        adjusted_dom = dt.day + first_day.weekday()
        return int((adjusted_dom - 1) / 7) + 1

    def generate_xlsx_report(self, workbook, lines):
        # 📊 Data structure: product_id → {(month, week): qty, …}
        product_data = defaultdict(lambda: defaultdict(float))
        product_meta = {}  # product_id → (order_qty, NOA date, last delivery date)

        months_set = set()

        for line in lines:
            current = line.from_date
            while current <= line.to_date:
                month_key = f"{month_name[current.month]} {current.year}"
                months_set.add(month_key)
                week = self.get_week_of_month(current)
                product_data[line.product_id.id][(month_key, week)] += line.target_quantity / (
                            (line.to_date - line.from_date).days + 1)
                current += timedelta(days=1)

            # 📊 Compute total planned qty for each product across all relevant plannings
            planning_ids = lines.mapped('planning_id').ids
            planned_products = self.env['so.production.planning'].browse(planning_ids).mapped('planned_product_ids')

            planned_qty_by_product = defaultdict(float)
            for planned in planned_products:
                planned_qty_by_product[planned.product_id.id] += planned.quantity


            # store meta info per product
            meta = product_meta.get(line.product_id.id)
            if meta:
                # update NOA and Last Delivery dates if needed
                meta['noa_date'] = min(meta['noa_date'], line.from_date)
                meta['last_delivery'] = max(meta['last_delivery'], line.to_date)
            else:
                product_meta[line.product_id.id] = {
                    'name': line.product_id.display_name,
                    'order_qty': planned_qty_by_product.get(line.product_id.id, 0.0),
                    'noa_date': line.from_date,
                    'last_delivery': line.to_date,
                }

        months = sorted(months_set, reverse=True)
        sheet = workbook.add_worksheet("Manufacturing Plan")

        header_fmt = workbook.add_format({'bold': True, 'bg_color': '#DCE6F1', 'border': 1, 'align': 'center'})
        cell_fmt = workbook.add_format({'border': 1})
        total_fmt = workbook.add_format({'bold': True, 'bg_color': '#F4CCCC', 'border': 1})

        # 📄 Static headers
        static_headers = ["Sl No.", "Product", "Order Qty", "NOA Date", "Last Delivery Date"]
        col = 0
        for h in static_headers:
            sheet.write(0, col, h, header_fmt)
            col += 1

        # 📅 Dynamic month/week headers
        month_start_col = col
        month_weeks = {}
        for month in months:
            sheet.merge_range(0, col, 0, col + 4, month, header_fmt)
            for w in range(1, 5):
                sheet.write(1, col, f"W{w}", header_fmt)
                month_weeks[(month, w)] = col
                col += 1
            sheet.write(1, col, "Total in Month", header_fmt)
            col += 1

        sheet.merge_range(0, col, 1, col, "Total Production Under Specific Package", header_fmt)

        row = 2
        sl_no = 1
        grand_totals = defaultdict(float)

        for product_id, weekly_data in product_data.items():
            meta = product_meta[product_id]

            sheet.write(row, 0, sl_no, cell_fmt)
            sheet.write(row, 1, meta['name'], cell_fmt)
            sheet.write(row, 2, meta['order_qty'], cell_fmt)
            sheet.write(row, 3, str(meta['noa_date']), cell_fmt)
            sheet.write(row, 4, str(meta['last_delivery']), cell_fmt)

            month_totals = defaultdict(float)

            for (month, week), qty in weekly_data.items():
                c = month_weeks.get((month, week))
                if c:
                    sheet.write(row, c, round(qty, 2), cell_fmt)
                    month_totals[month] += qty
                    grand_totals[(month, week)] += qty
                    grand_totals[(month, 'month')] += qty


            total_qty = 0.0

            # write total per month
            for month in months:
                c = month_weeks[(month, 4)] + 1  # "Total in Month" col
                total_qty+=round(month_totals[month], 2)
                sheet.write(row, c, round(month_totals[month], 2), cell_fmt)

            sheet.write(row, col, total_qty, header_fmt)

            row += 1
            sl_no += 1

        # 🔷 Totals row
        all_grand_totals = 0.0
        sheet.write(row, 0, "Total Production", total_fmt)
        for month in months:
            for w in range(1, 5):
                c = month_weeks[(month, w)]
                sheet.write(row, c, round(grand_totals[(month, w)], 2), total_fmt)
            c = month_weeks[(month, 4)] + 1
            sheet.write(row, c, round(grand_totals[(month, 'month')], 2), total_fmt)
            all_grand_totals += round(grand_totals[(month, 'month')], 2)

        sheet.write(row, col, all_grand_totals, header_fmt)
