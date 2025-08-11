# -*- coding: utf-8 -*-

{
    "name": "PASHA Loan Management",
    "summary": "Loan Management for PASHA",
    "description": """PASHA Loan Management""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.5",
    # any module necessary for this one to work correctly
    "depends": ["base", "mail", "portal", "account"],
    # always loaded
    "data": [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/cron.xml',
        'views/loan_view.xml',
        'views/loan_config_view.xml',
        'wizard/loan_interest_wizard_view.xml'
    ],
    "license": "LGPL-3",
    'application': True,
}
