# -*- coding: utf-8 -*-

{
    "name": "PASHA Accounting",
    "summary": "Account Management for PASHA",
    "description": """PASHA Accounting""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.2",
    # any module necessary for this one to work correctly
    "depends": ["base", "account", "nm_approval", "pasha_po_invoice", "accountant"],
    # always loaded
    "data": [
        'security/ir.model.access.csv',
        'views/account_move_form.xml',
        'wizard/sent_back_wizard_view.xml'
    ],
    "license": "LGPL-3",
}

