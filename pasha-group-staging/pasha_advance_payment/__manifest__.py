# -*- coding: utf-8 -*-

{
    "name": "PASHA Purchase Advance Payment",
    "summary": "Advance Payment Management for PASHA",
    "description": """PASHA Purchase Advance Payment""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.5",
    # any module necessary for this one to work correctly
    "depends": ["base", "mail", "purchase", "misl_rfq", "pasha_invoice_payment", "nm_approval"],
    # always loaded
    "data": [
        'security/ir.model.access.csv',
        'views/purchase_order_views.xml',
        'views/account_move_view.xml',
        'views/account_payment_form.xml',
        'wizard/sent_back_wizard_view.xml'
    ],
    "license": "LGPL-3",
}

