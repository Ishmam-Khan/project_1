{
    'name': "Money Requisition",

    'summary': "This module is used for Money Requisitions and approval purposes",

    'description': """
    With the help of this module for specific purchases the money requisition to the proper authority can be done. 
    """,

    'author': "Mir Info Systems Ltd Team",
    'website': "https://mirinfosys.com/",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Accounting/Accounting',
    'version': '18.0.2.0.1',

    # any module necessary for this one to work correctly
    'depends': ['misl_requisition', 'account', 'misl_rfq', 'project'],

    # always loaded
    'data': [
        "security/ir.model.access.csv",
        'security/money_requisition_security.xml',
        'security/money_requisition_record_rules.xml',
        'data/money_requisition_sequences.xml',
        'data/expenses_config.xml',
        'views/money_requisition_views.xml',
        'views/money_requisition_menues.xml',
        'views/inherited_stock_picking_view.xml',
        'views/inherited_account_move_view.xml',
        'views/inherited_account_payment_register_view.xml',
        'views/inherited_account_journal_view.xml',
        'views/inherited_requisition_master_view.xml',
        'report/print_money_requisition_view.xml',
        'wizard/multi_purchase_to_money_req_wizard_view.xml',
        'wizard/sent_back_money_wizard_view.xml',
        'wizard/payment_return_jounal_wizard_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    "license": "LGPL-3",
    "application": True
}
