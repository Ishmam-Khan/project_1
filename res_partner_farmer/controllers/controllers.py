# -*- coding: utf-8 -*-
# from odoo import http


# class ResPartnerFarmer(http.Controller):
#     @http.route('/res_partner_farmer/res_partner_farmer', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/res_partner_farmer/res_partner_farmer/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('res_partner_farmer.listing', {
#             'root': '/res_partner_farmer/res_partner_farmer',
#             'objects': http.request.env['res_partner_farmer.res_partner_farmer'].search([]),
#         })

#     @http.route('/res_partner_farmer/res_partner_farmer/objects/<model("res_partner_farmer.res_partner_farmer"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('res_partner_farmer.object', {
#             'object': obj
#         })

