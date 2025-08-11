# -*- coding: utf-8 -*-
{
    "name": "Requisition Management",
    "summary": """
       Requisition Management.""",
    "description": """
        This module contains requisition related customization with specific workflow.
    """,
    "author": "MISL",
    "website": "",
    "category": "Purchase",
    "version": "18.0.1.1.2",
    "application": True,
    # any module necessary for this one to work correctly
    "depends": [
        "hr",
        "purchase_requisition_stock",
        "nm_approval",
        "project",
        "pasha_budget_management"
    ],
    # always loaded
    "data": [
        "security/requisition_approval_security.xml",
        "security/ir.model.access.csv",
        "security/requisition_record_rules.xml",
        "views/requisition_views.xml",
        "data/requisition_sequences.xml",
        "views/product_service_requisition_line_view.xml",
        "views/approval_config_view.xml",
        "views/requisition_menus.xml",
        "views/res_config.xml",
        "views/inherit_purchase_order_view.xml",
        "views/inherit_stock_picking_view.xml",
        "views/inherit_stock_picking_views.xml",
        "views/inherit_employee_transfer_views.xml",
        'views/inherited_project_project_view.xml',
        'views/inherit_budget_management_view.xml',
        "data/requisition_form_format.xml",
        "report/requisition_form.xml",
        "report/requisition_form_table_layout_template.xml",
        "report/inherit_stock_report_delivery_document.xml",
        'wizard/sent_back_wizard_view.xml',
        'wizard/multi_purchase_requisition_wizard_view.xml',
        # 'wizard/multi_purchase_to_money_req_wizard_view.xml',

    ],
    "assets": {
        "web.assets_backend": [
            "misl_requisition/static/src/css/custom_style.css",
        ],
    },
    # only loaded in demonstration mode
    "demo": [

    ],
    "license": "LGPL-3",
}
