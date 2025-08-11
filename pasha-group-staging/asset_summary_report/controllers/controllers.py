# -*- coding: utf-8 -*-
# from odoo import http


# class AssetSummaryReport(http.Controller):
#     @http.route('/asset_summary_report/asset_summary_report', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/asset_summary_report/asset_summary_report/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('asset_summary_report.listing', {
#             'root': '/asset_summary_report/asset_summary_report',
#             'objects': http.request.env['asset_summary_report.asset_summary_report'].search([]),
#         })

#     @http.route('/asset_summary_report/asset_summary_report/objects/<model("asset_summary_report.asset_summary_report"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('asset_summary_report.object', {
#             'object': obj
#         })

