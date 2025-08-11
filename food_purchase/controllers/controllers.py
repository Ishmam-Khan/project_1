# -*- coding: utf-8 -*-
# from odoo import http


# class FoodPurchase(http.Controller):
#     @http.route('/food_purchase/food_purchase', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/food_purchase/food_purchase/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('food_purchase.listing', {
#             'root': '/food_purchase/food_purchase',
#             'objects': http.request.env['food_purchase.food_purchase'].search([]),
#         })

#     @http.route('/food_purchase/food_purchase/objects/<model("food_purchase.food_purchase"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('food_purchase.object', {
#             'object': obj
#         })

