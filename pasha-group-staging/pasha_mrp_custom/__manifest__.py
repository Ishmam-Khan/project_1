{
    'name': 'Pasha MRP Custom',
    'version': '18.0.0.9',
    'summary': 'Manufacturing Customization',
    'description': """
        Manufacturing customization
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Manufacturing',
    'depends': ['base', 'mrp', 'sale_management', 'sale', 'so_production_planning', 'stock', 'repair', 'misl_requisition'],
    'data': [
        'security/ir.model.access.csv',
        'wizards/sale_order_create_project_wizard_views.xml',
        'views/mrp_production_views.xml',
        'views/sale_order_view_inherit.xml',
        'views/stock_scrap_inherit.xml',
        'views/inherited_store_requisition_view.xml',
        'views/repair_order_inherit.xml',
        'views/product_template_inherit.xml',
        'wizards/mrp_scrap_wizard.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}