# -*- coding: utf-8 -*-
# from odoo import http


# class FundTransfer(http.Controller):
#     @http.route('/fund_transfer/fund_transfer', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/fund_transfer/fund_transfer/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('fund_transfer.listing', {
#             'root': '/fund_transfer/fund_transfer',
#             'objects': http.request.env['fund_transfer.fund_transfer'].search([]),
#         })

#     @http.route('/fund_transfer/fund_transfer/objects/<model("fund_transfer.fund_transfer"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('fund_transfer.object', {
#             'object': obj
#         })

