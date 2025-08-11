# -*- coding: utf-8 -*-
# from odoo import http


# class InventoryAdjustment(http.Controller):
#     @http.route('/inventory_adjustment/inventory_adjustment', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/inventory_adjustment/inventory_adjustment/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('inventory_adjustment.listing', {
#             'root': '/inventory_adjustment/inventory_adjustment',
#             'objects': http.request.env['inventory_adjustment.inventory_adjustment'].search([]),
#         })

#     @http.route('/inventory_adjustment/inventory_adjustment/objects/<model("inventory_adjustment.inventory_adjustment"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('inventory_adjustment.object', {
#             'object': obj
#         })

