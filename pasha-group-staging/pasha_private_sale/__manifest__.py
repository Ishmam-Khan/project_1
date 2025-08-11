{
    'name': 'Pasha Private Sale',
    'version': '18.0.1.1.0',
    'summary': 'Manage private sales for Pasha Group.',
    'description': 'This module allows the Pasha Group to manage private sales, including customer-specific offers and discounts.',
    'category': 'Sales',
    'author': 'Mir Info Systems Ltd.',
    'website': 'https://mirinfosys.com/',
    'license': 'LGPL-3',
    'depends': [
        'sale',
        'sale_crm',
        'contacts',
        'project',
        'misl_partner'
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/crm_pipeline_view_inherit.xml',
        'views/crm_stage_view_inherit.xml',
        'views/sale_order_view_inherit.xml',
        'views/sales_stage_views.xml',
        'views/product_template_inherit_view.xml',
        'views/inherited_stock_picking_delivery_view.xml',
        'data/sales_stage_data.xml',
        'data/mail_template_layout_custom.xml',
        'report/report_custom_quotation.xml',
    ],

    'demo': [

    ],
    'installable': True,
    'auto_install': False,
    'application': True
}
