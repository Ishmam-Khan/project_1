# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Brac Farm System',
    'depends': ['base'],
    'author': 'Ishmam Khan',
    'category': 'Farm',
    'version': '76.0',
    'summary': 'Manage animals',
    'description': 'A module to manage animals in a firm in Odoo',
    'depends': [
        'mail',
        'product',
        'account',
        'stock'
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/milk_sheet_sequence.xml',
        'data/inventory_sequence.xml',
        'wizard/view_wizard.xml',
        'views/view_animal_farm.xml',
        'views/view_config.xml',
        'views/milk_view.xml',
        'views/view_milk_inventory.xml',
        'views/view_manure.xml',
        'views/menu.xml',

    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
