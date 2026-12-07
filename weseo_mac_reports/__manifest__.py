# -*- coding: utf-8 -*-
{
    'name': 'WESEO – MAC Documents',
    'version': '19.0.1.0.20',
    'license': 'OPL-1',
    'author': 'WESEO',
    'category': 'Sales/Sales',
    'summary': 'Quotation, order, delivery slip and invoice in the MAC layout',
    'depends': [
        'sale_stock',
        'sale_pdf_quote_builder',
        'account',
        'weseo_sale_whole_units',
    ],
    'data': [
        'report/report_templates.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}

