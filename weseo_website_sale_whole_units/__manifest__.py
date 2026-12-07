{
    'name': 'WESEO Website Sale Whole Units',
    'version': '19.0.1.0.0',
    'category': 'Website/eCommerce',
    'summary': 'Whole packs in the shop: the cart rounds up and says so, product page '
               'and cart show what a pack holds',
    'description': """
WESEO Website Sale Whole Units
==============================

The shop side of ``weseo_sale_whole_units``, installed with it automatically when
the database has a shop.

* A cart quantity in a whole-units unit is rounded **up**, and the customer is
  told: *Sealant is sold in whole units (Carton) only. The quantity was rounded
  up to 3.*
* The product page says what one unit holds, under the add-to-cart button: *1
  Carton = 12 Piece*. It is shown when all variants of the product hold the same,
  because the line is rendered with the page and does not follow a variant change.
* Each cart line says the same for its own unit: *12 Piece / Carton*.

The price per piece needs no code: with *Product Reference Price* turned on in
the website settings, Odoo shows it on the product page and in the cart line,
computed from the price the logged-in customer actually pays.
""",
    'author': 'WESEO Digital Service GmbH',
    'website': 'https://weseo.at',
    'license': 'LGPL-3',
    'depends': [
        'weseo_sale_whole_units',
        'website_sale',
    ],
    'data': [
        'templates/product_page_templates.xml',
        'templates/cart_templates.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
