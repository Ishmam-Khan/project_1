from odoo import models, fields
import io
import xlsxwriter
import base64

class AssetSummaryReportWizard(models.TransientModel):
    _name = 'asset.summary.report.wizard'
    _description = 'Asset Summary Report Wizard'

    model_id = fields.Many2one('account.asset', string="Asset Model")
    product_id = fields.Many2one('product.product', string="Product")
    asset_location_id = fields.Many2one('stock.warehouse', string='Asset Location')

    def generate_xlsx_report(self):
        domain = []
        if self.model_id:
            domain.append(('model_id', '=', self.model_id.id))
        if self.product_id:
            domain.append(('product_id', '=', self.product_id.id))
        if self.asset_location_id:
            domain.append(('asset_location_id', '=', self.asset_location_id.id))

        assets = self.env['account.asset'].search(domain)

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Asset Summary')

        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center', 'bg_color': '#E6F0FA', 'border': 1})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#003087', 'font_color': 'white', 'align': 'center', 'border': 1})
        row_format_1 = workbook.add_format({'bg_color': '#FFFFFF', 'border': 1})
        row_format_2 = workbook.add_format({'bg_color': '#F5F7FA', 'border': 1})
        money_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right', 'border': 1})
        default_format = workbook.add_format({'align': 'left', 'border': 1})

        # Merge company name on top row
        company_name = self.env.company.name
        sheet.merge_range('A1:G1', f'{company_name} - Asset Summary Report', title_format)

        headers = ['Asset', 'Product', 'Quantity', 'Asset Location', 'Original Value', 'Depreciable Value', 'Book Value']
        for col, header in enumerate(headers):
            sheet.write(1, col, header, header_format)

        row = 2
        for i, asset in enumerate(assets):
            format_row = row_format_1 if i % 2 == 0 else row_format_2
            depreciable_value = asset.original_value - asset.salvage_value

            sheet.write(row, 0, asset.name or '', format_row)
            sheet.write(row, 1, asset.product_id.name or '', format_row)
            sheet.write(row, 2, asset.quantity or 0.0, format_row)
            sheet.write(row, 3, asset.asset_location_id.name or '', format_row)
            sheet.write(row, 4, asset.original_value or 0.0, money_format)
            sheet.write(row, 5, depreciable_value or 0.0, money_format)
            sheet.write(row, 6, asset.book_value or 0.0, money_format)
            row += 1

        for col in range(len(headers)):
            sheet.set_column(col, col, 20)

        workbook.close()
        output.seek(0)
        file_data = output.read()
        output.close()

        # Create attachment for download
        attachment = self.env['ir.attachment'].create({
            'name': 'asset_summary.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(file_data),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }