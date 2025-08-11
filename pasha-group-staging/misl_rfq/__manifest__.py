# -*- coding: utf-8 -*-
{
    'name': 'MISL RFQ',

    'version': '18.0.1.4.1',

    'category': 'Purchase',
    'summary': 'Requisition For Quotation',
    'description': 'Requisition For Quotation',
    'author': 'Mehedi Khan',
    'maintainer': 'MISL',
    'license': 'LGPL-3',

    'depends': ['base', 'misl_requisition', 'project_purchase'],

    'data': [
        'security/ir.model.access.csv',
        'security/multi_company_security_rules.xml',

        'data/requisition_master_action.xml',
        'data/purchase_requisition_seq.xml',
        'data/rfq_seq.xml',
        'data/qo_seq.xml',
        'data/cs_seq.xml',

        'views/request_for_quotation.xml',
        'views/res_requisition_master.xml',
        'views/res_purchase_order.xml',
        'views/quotation_order_view.xml',
        'views/comparative_statement_view.xml',
        'views/res_config_settings.xml',

        'wizard/rfq_send_back.xml',
        'wizard/po_send_back.xml',
        'wizard/cs_send_back.xml',
        'wizard/purchase_req_wizard_view.xml',
        'wizard/purchase_order_wizard_view.xml',
        'wizard/res_pr_to_po_wizard_view.xml',
    ],
}
