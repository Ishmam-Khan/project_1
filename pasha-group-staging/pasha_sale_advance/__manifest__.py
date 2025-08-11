# -*- coding: utf-8 -*-

{
    "name": "PASHA Sales Advance Management",
    "summary": "Sales Advance Management for PASHA",
    "description": """PASHA Sales Advance Management""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.2",
    # any module necessary for this one to work correctly
    "depends": ["base", "mail", "portal", "sale", "account"],
    # always loaded
    "data": [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'views/sale_order_view.xml',
        'views/advance_management_view.xml',
        'views/account_move_view.xml',
        'views/res_config_settings.xml',
        'wizard/advance_adjustment_wizard.xml'
    ],
    "license": "LGPL-3",
}

