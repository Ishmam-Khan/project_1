# -*- coding: utf-8 -*-
# from odoo import http


# class ResPartnerFarmerInherit(http.Controller):
#     @http.route('/res_partner_farmer_inherit/res_partner_farmer_inherit', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/res_partner_farmer_inherit/res_partner_farmer_inherit/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('res_partner_farmer_inherit.listing', {
#             'root': '/res_partner_farmer_inherit/res_partner_farmer_inherit',
#             'objects': http.request.env['res_partner_farmer_inherit.res_partner_farmer_inherit'].search([]),
#         })

#     @http.route('/res_partner_farmer_inherit/res_partner_farmer_inherit/objects/<model("res_partner_farmer_inherit.res_partner_farmer_inherit"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('res_partner_farmer_inherit.object', {
#             'object': obj
#         })

