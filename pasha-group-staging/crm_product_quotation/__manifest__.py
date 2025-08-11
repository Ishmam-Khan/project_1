{
    "name" : "Pipeline/CRM Product to Quotation",
    "version" : "18.0.0.0.3",
    "category" : "Sales",
    'summary': 'Pipeline Product to Quotation CRM Product to Sales Order',
    "description": """
       CRM Product to Quotation Odoo App helps users to easily create, manage, and track quotation directly from the pipeline view. This app integrates seamlessly with the CRM, allowing users to add multiple product to lead or pipeline, and create sales quotation directly from the CRM. This makes it easy to create accurate and detailed quotation that are tailored to the specific needs of each customer. In addition, the app allows users to track the quotation from CRM using smart buttons.
    """,
    "author": "MISL",
    'website': 'https://www.mirinfosys.com',
    "depends": [
        'base',
        'crm',
        'product',
        'account',
        'sale_management',
        'sale_crm',
        'pasha_private_sale',
        'misl_partner',
    ],
    "data": [
          'security/ir.model.access.csv',
          'views/crm_lead_inherit.xml',
          'views/sale_crm_view.xml',          
    ],
    "license":'LGPL-3',
    "auto_install": False,
    "installable": True,

}

