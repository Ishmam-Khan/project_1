{
    'name': 'SO Production Planning',
    'version': '18.0.1.0.8',
    'summary': 'Single Sales Order Production Planning',
    'description': """
        Create production plans from individual sales orders with detailed planning lines
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Manufacturing',
    'depends': ['base', 'sale_management', 'mrp'],
    'data': [
        'security/groups.xml',
        'security/so_production_planning_rules.xml',
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'views/so_production_planning_views.xml',
        'views/mrp_production_views.xml',
        'wizards/mo_selection_wizard.xml',
        'wizards/manufacturing_monthly_plan_wizard_view.xml',
        'wizards/so_production_planning_product_wizard_view.xml',
        'views/menu_views.xml',

    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}