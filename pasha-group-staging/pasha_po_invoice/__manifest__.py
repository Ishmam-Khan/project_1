# -*- coding: utf-8 -*-
{
    "name": "PASHA PO Invoice",
    "summary": "PASHA PO Invoice.",
    "description": """PASHA PO Invoice.
    """,
    "author": "Mehedi Khan",
    "website": "https://www.misl.com",
    # for the full list
    "category": "invoice",
    "version": "18.0.1.0.5",
    # any module necessary for this one to work correctly
    "depends": ['base', 'purchase', 'nm_approval', 'stock', 'account', 'accountant'],
    # always loaded
    "data": [
        "security/ir.model.access.csv",
        "data/stock_picking_create_invoice_action.xml",
        "wizard/sent_back_invoice_wizard_view.xml",
        "views/res_account_move_view.xml",
    ],
    "license": "LGPL-3",
}
