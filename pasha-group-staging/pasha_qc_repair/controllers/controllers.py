# -*- coding: utf-8 -*-
# from odoo import http


# class PashaQcRepair(http.Controller):
#     @http.route('/pasha_qc_repair/pasha_qc_repair', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/pasha_qc_repair/pasha_qc_repair/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('pasha_qc_repair.listing', {
#             'root': '/pasha_qc_repair/pasha_qc_repair',
#             'objects': http.request.env['pasha_qc_repair.pasha_qc_repair'].search([]),
#         })

#     @http.route('/pasha_qc_repair/pasha_qc_repair/objects/<model("pasha_qc_repair.pasha_qc_repair"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('pasha_qc_repair.object', {
#             'object': obj
#         })

