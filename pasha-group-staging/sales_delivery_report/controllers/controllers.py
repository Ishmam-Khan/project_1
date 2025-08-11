# -*- coding: utf-8 -*-
# from odoo import http


# class SalesDeliveryReport(http.Controller):
#     @http.route('/sales_delivery_report/sales_delivery_report', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/sales_delivery_report/sales_delivery_report/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('sales_delivery_report.listing', {
#             'root': '/sales_delivery_report/sales_delivery_report',
#             'objects': http.request.env['sales_delivery_report.sales_delivery_report'].search([]),
#         })

#     @http.route('/sales_delivery_report/sales_delivery_report/objects/<model("sales_delivery_report.sales_delivery_report"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('sales_delivery_report.object', {
#             'object': obj
#         })

