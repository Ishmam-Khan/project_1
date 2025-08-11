{
    'name': 'Farmers',
    'version': '1.0',
    'depends': ['base', 'contacts'],
    'author': 'Ishmam',
    'category': 'Custom',
    'summary': 'Manage farmers using res.partner model',
    'data': [
        # 'security/ir.model.access.csv',
        'views/menu.xml',
        'views/views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
