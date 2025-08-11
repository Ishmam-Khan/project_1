{
    'name': 'Invoice Payment',
    'version': '18.0.0.0.2',
    'summary': 'Invoice Payment',
    'description': """
        Create Invoice wise Payment from Accounting module
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Accounting',
    'depends': ['base', 'accountant', 'sale', 'purchase'],
    'data': [
        'security/payment_approval_security.xml',
        'views/inherit_account_payment_view.xml'
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}