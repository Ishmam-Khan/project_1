# -*- coding: utf-8 -*-
# from odoo import http


# class MislMoneyRequisition(http.Controller):
#     @http.route('/misl_money_requisition/misl_money_requisition', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/misl_money_requisition/misl_money_requisition/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('misl_money_requisition.listing', {
#             'root': '/misl_money_requisition/misl_money_requisition',
#             'objects': http.request.env['misl_money_requisition.misl_money_requisition'].search([]),
#         })

#     @http.route('/misl_money_requisition/misl_money_requisition/objects/<model("misl_money_requisition.misl_money_requisition"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('misl_money_requisition.object', {
#             'object': obj
#         })

