# -*- coding: utf-8 -*-
{
    'name': 'Skill Path',
    'version': '19.0.1.0.1',
    'license': 'OPL-1',
    'author': 'WESEO',
    'category': 'Human Resources',
    'summary': 'Skill tree, profile group, proof bar, strategic alert and company rewards',
    'description': ' ',
    'depends': [
        'hr_skills',
        'mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/skill_path_rules.xml',
        'data/skill_band_data.xml',
        'data/skill_milestone_rule_data.xml',
        'views/hr_employee_views.xml',
        'views/skill_catalog_views.xml',
        'views/skill_rating_views.xml',
        'views/skill_reward_views.xml',
        'views/skill_path_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'skill_path/static/src/scss/skill_path.scss',
            'skill_path/static/src/xml/skill_path_tree.xml',
            'skill_path/static/src/js/skill_path_tree.js',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
