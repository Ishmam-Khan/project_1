{
    'name': 'LC Management',

    'version': '18.0.1.5.5',

    'category': 'Purchase',
    'sequence': 1,
    'summary': 'Manage your foreign purchase activities',
    'description': """Manage your foreign purchase activities.""",
    'author': 'Mir InfoSys',
    'depends': [
        'base', 'purchase', 'mail', 'stock', 'accountant', 'stock_landed_costs', 'stock_accountant',
        'misl_requisition', 'pasha_loan_management','misl_partner', 'pasha_mrp_custom',
    ],
    'data': [
        'security/lc_groups.xml',
        'security/ir.model.access.csv',
        'data/lc_sequence.xml',
        'wizard/add_custom_payment_wizard_view.xml',
        'wizard/add_vendor_bill_view.xml',
        'wizard/custom_duty_wizard_vew.xml',
        'views/menu_items.xml',
        'views/letter_credit_views.xml',
        'views/purchase_order_view.xml',
        'views/account_move_custom.xml',
        'views/landed_cost_template_views.xml',
        'views/stock_landed_cost_view.xml',
    ],
    'application': True,
    'license': 'LGPL-3',
}
