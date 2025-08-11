# -*- coding: utf-8 -*-
{
    'name': "Inventory Report",
    'summary': "Short (1 phrase/line) summary of the module's purpose",
    'description': """ Stock Report """,
    'author': "MISL",
    'website': "https://www.mirinfosys.com",
    'category': 'Uncategorized',
    'version': '18.1',
    'depends': ['base', 'report_xlsx', 'stock', 'sale_stock'],

    'data': [
        'security/ir.model.access.csv',
        'security/security_groups.xml',
        'report/report_action.xml',
        'wizard/stock_report_wizard_view.xml',
    ],

    'icon': '/inventory_report/static/description/icon.png',
    'application': True,
    'license': 'LGPL-3',
    'sequence': 1,
}
