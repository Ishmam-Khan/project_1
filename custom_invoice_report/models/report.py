from odoo import models, api


class ReportInvoiceCustom(models.AbstractModel):
    _inherit = 'report.account.report_invoice'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['account.move'].browse(docids)
        partner = docs[0].partner_id

        return {
            'doc_ids': docids,
            'doc_model': 'account.move',
            'docs': docs,
            'customer_info': {
                'name': partner.name,
                'email': partner.email,
                'phone': partner.phone,
            }
        }
