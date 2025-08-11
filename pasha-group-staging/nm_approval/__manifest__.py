# -*- coding: utf-8 -*-
{
    'name': "Dynamic Approval System",

    'summary': "This module is for managing all kinds of dynamic approval system.",

    'description': """
Long description of module's purpose
    """,

    'author': "Farhan",
    'website': "https://www.techetronventures.com",

    'category': 'Uncategorized',
    'version': '18.0.1.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base', 'portal'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/approval_multi_company_security_groups.xml',
        'views/approval_view.xml',
    ],
    'license': 'LGPL-3',
}

