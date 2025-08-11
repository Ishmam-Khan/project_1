# -*- coding: utf-8 -*-
# from odoo import http


# class SalesOverrideRemark(http.Controller):
#     @http.route('/sales_override_remark/sales_override_remark', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/sales_override_remark/sales_override_remark/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('sales_override_remark.listing', {
#             'root': '/sales_override_remark/sales_override_remark',
#             'objects': http.request.env['sales_override_remark.sales_override_remark'].search([]),
#         })

#     @http.route('/sales_override_remark/sales_override_remark/objects/<model("sales_override_remark.sales_override_remark"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('sales_override_remark.object', {
#             'object': obj
#         })

