# -*- coding: utf-8 -*-

{
    "name": "PASHA Tender",
    "summary": "PASHA Tender.",
    "description": """PASHA Tender.""",
    "author": "Mehedi Khan",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.1.1.8",
    # any module necessary for this one to work correctly
    "depends": ["base", "mail", "account", "product", "purchase", "misl_money_requisition", "calendar", "sale"],
    # always loaded
    "data": [
        "security/ir.model.access.csv",
        "security/multi_company_security_rules.xml",

        "data/tender_submission_email_template.xml",
        "data/tender_seq.xml",
        "data/tender_opening_cron.xml",
        "data/tender_contract_mail_template.xml",
        "data/mail_templates.xml",

        "reports/tender_preparation_report.xml",

        "views/tender_floating_view.xml",
        "views/bank_guarantee_view.xml",
        "views/joint_venture_view.xml",
        "views/prebid_meeting_view.xml",
        "views/tender_preparation_view.xml",
        "views/res_config_settings.xml",
        "views/res_purchase_order.xml",
        "views/res_money_requisition_view.xml",
        "views/res_partner.xml",
        "views/performance_guarantee_view.xml",
        "views/tender_opening_view.xml",
        "views/advance_performance_guarantee_view.xml",
        "views/sale_order_view.xml",
        "views/all_tenders_views.xml",
        "views/tenders_list_views.xml",
        "views/upcoming_tenders_views.xml",
        "views/tender_opening_status_view.xml",

        "wizard/apg_extension_history_view.xml",
        "wizard/bg_extension_view.xml",
        "wizard/performance_wizard_view.xml",
        "wizard/noa_wizard_view.xml",
        "wizard/tl_to_ut_tenders_wizard_view.xml",
        "wizard/wizard_tender_report_view.xml",
    ],
    "license": "LGPL-3",
}

