{
    'name': 'Pasha Production Report',
    'version': '18.0.0.0.1',
    'summary': 'Pasha Production Report',
    'description': """
        Create production report with detailed information of production.
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Manufacturing',
    'depends': ['base','sale_management', 'mrp', 'so_production_planning'],
    'data': [
        'security/ir.model.access.csv',

        'reports/daily_production_report.xml',
        'reports/production_planning_print_report.xml',
        'reports/production_planning_report.xml',
        'reports/paperformat.xml',

        'views/reports.xml',

        'wizards/planning_report_wizard.xml',
        'wizards/daily_production_report_wizard.xml',
        'wizards/production_planning_print.xml',

        'views/menu_views.xml',

    ],
    'installable': True,
    'license': 'LGPL-3',
    'auto_install': False,
}