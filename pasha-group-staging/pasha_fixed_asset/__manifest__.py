# -*- coding: utf-8 -*-

{
    "name": "PASHA Fixed Asset",
    "summary": "Asset Management for PASHA",
    "description": """PASHA Fixed Asset.""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.1",
    # any module necessary for this one to work correctly
    "depends": ["base", "mail", "account", "product", "account_accountant", "account_asset"],
    # always loaded
    "data": [
        "views/account_move_view.xml",
        'views/account_asset_view.xml',
        'views/product_product_view.xml'
    ],
    "license": "LGPL-3",
}

