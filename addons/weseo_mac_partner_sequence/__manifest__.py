# -*- coding: utf-8 -*-
{
    'name': 'WESEO – MAC Contact Numbers',
    'version': '19.0.1.0.0',
    'license': 'OPL-1',
    'author': 'WESEO',
    'category': 'Sales/CRM',
    'summary': 'Customer and supplier numbers on contacts',
    'depends': [
        'mail',
        'contacts',
        'account',
        'base_setup',
    ],
    'data': [
        'data/ir_sequence.xml',
        'views/res_partner_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
