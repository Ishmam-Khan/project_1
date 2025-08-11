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
            domain.append(('id', '=', self.model_id.id))  # Filtering exact asset if selected
        if self.product_id:
            domain.append(('product_id', '=', self.product_id.id))
        if self.asset_location_id:
            domain.append(('asset_location_id', '=', self.asset_location_id.id))

        assets = self.env['account.asset'].search(domain)

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Asset Summary')

        # Header
        headers = ['Asset Name', 'Product', 'Asset Location', 'Quantity']
        for col, header in enumerate(headers):
            sheet.write(0, col, header)

        # Content
        row = 1
        for asset in assets:
            sheet.write(row, 0, asset.name or '')
            sheet.write(row, 1, asset.product_id.name if asset.product_id else '')
            sheet.write(row, 2, asset.asset_location_id.name if asset.asset_location_id else '')
            sheet.write(row, 3, asset.quantity if hasattr(asset, 'quantity') else 1)
            row += 1

        workbook.close()
        output.seek(0)
        file_data = output.read()
        output.close()

        # Generate download URL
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
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }
