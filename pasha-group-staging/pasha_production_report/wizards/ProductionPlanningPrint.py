from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import io
import base64
import xlsxwriter
from datetime import date

class ProductionPlanningPrintReportWizard(models.TransientModel):
    _name = "production.planning.print.report.wizard"
    _description = "Production Planning Report Generator"

    date_from = fields.Date(
        string='From Date',
        required=True,
        default=lambda self: date.today().replace(day=1)
    )
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)
    plan_ids = fields.Many2many(
        'so.production.planning',
        string='Plans',
        relation='prod_plan_wiz_so_plan_rel',
        column1='wizard_id',
        column2='plan_id'
    )
    product_ids = fields.Many2many('product.product', string='Products')
    company_id = fields.Many2one("res.company", string="Company", required=True, default=lambda self: self.env.company)

    lines = fields.Binary(compute="_compute_report_data")
    ctx = fields.Binary(compute="_compute_report_data")

    def _compute_report_data(self):
        for record in self:
            query = """
                SELECT 
                    row_number() OVER (ORDER BY pl.id) AS sn,
                    pp.name AS plan_ref,
                    so.name AS so_ref,
                    pt.name->>'en_US' AS product,
                    pl.from_date AS start_date,
                    pl.to_date AS end_date,
                    pl.target_quantity,
                    mp.name AS mo_ref,
                    mp.state AS mo_state,
                    pl.remarks
                FROM so_production_planning_line pl
                LEFT JOIN so_production_planning pp ON pl.planning_id = pp.id
                LEFT JOIN sale_order so ON pp.sale_order_id = so.id
                LEFT JOIN product_product pr ON pl.product_id = pr.id
                LEFT JOIN product_template pt ON pr.product_tmpl_id = pt.id
                LEFT JOIN mrp_production mp ON pl.mrp_id = mp.id
                WHERE pp.state = 'confirmed'
                AND pl.from_date BETWEEN %s AND %s
            """

            params = [record.date_from, record.date_to]
            conditions = []

            if record.plan_ids:
                plan_ids = tuple(record.plan_ids.ids)
                conditions.append("pl.planning_id IN %s")
                params.append(plan_ids)

            if record.product_ids:
                product_ids = tuple(record.product_ids.ids)
                conditions.append("pl.product_id IN %s")
                params.append(product_ids)

            if conditions:
                query += " AND " + " AND ".join(conditions)

            self.env.cr.execute(query, params)
            results = self.env.cr.dictfetchall()

            # Report Exception handling(future updates)
            # if not results:
            #     raise UserError(_("No confirmed production plans found for the selected criteria."))

            record.lines = results
            record.ctx = {
                "company": record.company_id.name,
                "start": record.date_from.strftime('%d/%m/%Y'),
                "end": record.date_to.strftime('%d/%m/%Y')
            }

    def print_preview(self, report_type="qweb-html"):
        report = self.env.ref("pasha_production_report.production_planning_print_report_preview_action")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf(self):
        return self.print_preview("qweb-pdf")

    def print_xl(self):
        self.ensure_one()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        # Generate Excel report
        self.generate_xlsx_report(workbook, self.lines)

        workbook.close()
        output.seek(0)
        attachment = self.env['ir.attachment'].create({
            'name': f"Production_Plan_{datetime.now().strftime('%Y%m%d')}.xlsx",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment.id}",
            "target": "download",
        }

    def generate_xlsx_report(self, workbook, lines):
        sheet = workbook.add_worksheet('Production Plan')
        bold = workbook.add_format({"bold": True, "font_size": 12})
        header_format = workbook.add_format({
            "bold": True,
            "bg_color": "#E0E0E0",
            "border": 1,
            "align": "center",
            "valign": "vcenter"
        })
        date_format = workbook.add_format({"num_format": "dd/mm/yyyy", "font_size": 11})
        amount_format = workbook.add_format({"num_format": "#,##0", "font_size": 11})

        # Header setup
        headers = [
            ("SL No.", 8),
            ("Plan Ref", 15),
            ("SO Ref", 15),
            ("Product", 25),
            ("Start Date", 12),
            ("End Date", 12),
            ("Target Qty", 12),
            ("MO Ref", 15),
            ("Status", 12),
            ("Remarks", 30)
        ]

        for col, (header, width) in enumerate(headers):
            sheet.set_column(col, col, width)
            sheet.write(0, col, header, header_format)

        # Write data
        for row, line in enumerate(lines, start=1):
            sheet.write_number(row, 0, line['sn'])
            sheet.write(row, 1, line['plan_ref'])
            sheet.write(row, 2, line['so_ref'])
            sheet.write(row, 3, line['product'])
            sheet.write_datetime(row, 4, line['start_date'], date_format)
            sheet.write_datetime(row, 5, line['end_date'], date_format)
            sheet.write_number(row, 6, line['target_quantity'], amount_format)
            sheet.write(row, 7, line['mo_ref'] or 'Draft')
            sheet.write(row, 8, line['mo_state'].capitalize() if line['mo_state'] else 'Draft')
            sheet.write(row, 9, line['remarks'] or '')