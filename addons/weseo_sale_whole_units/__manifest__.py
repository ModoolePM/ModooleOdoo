{
    'name': 'WESEO Sale Whole Units',
    'version': '19.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Sell in whole packs only (carton, crate, bag, pallet): quantities are '
               'rounded up, and quotations and invoices show the content per pack and '
               'the price per piece',
    'description': """
WESEO Sale Whole Units
======================

A wholesaler sells sealant by the carton of twelve, never a single cartridge. The
customer still wants to see what a cartridge costs, and how many are in a carton.

The pack is the unit
--------------------

The pack is the product's unit of measure: a unit *Carton*, *Crate*, *Bag* or
*Pallet*. Tick *Whole Units Only* on that unit. Every quotation and order line in
it is rounded **up** to a whole number: 2.5 cartons become 3, 0.2 become 1. The
rounding runs on save, so it holds for the back office, the portal, imports and
the API alike; in the form it happens as soon as the quantity is typed, with a
notice.

Lines in a larger unit (a pallet defined relative to the carton) are rounded in
their own unit: 1.5 pallets become 2 pallets.

Content per pack
----------------

How many pieces a pack holds is Odoo's own *Reference Unit* on the product
(``base_unit_count``, with ``base_unit_id`` as the name of the piece, e.g.
*Piece*, *Can*, *Litre*). Turn on *Base Unit Price* in the sales settings to see
the fields. It is set per variant, so a 310 ml cartridge in cartons of 12 and a
600 ml foil pack in cartons of 20 can be variants of one product.

Quotations, orders and invoices then show, for every line in a pack:

* Content, e.g. *12 Piece*; a pallet line shows the pieces of the whole pallet
* Price per Piece
* Pack Price, which is Odoo's unit price of the line

Documents without any pack line look exactly like the standard. The customer
portal shows content and price per piece under quantity and price.

Limit
-----

The reference unit holds the content, so it is no longer free for a legal base
price (price per litre or kilogram in B2C). A shop that needs both overrides
``product.product._weseo_pack_content()`` and reads the content from a field of
its own; rounding and documents follow without further change.

Not covered: purchase, deliveries, and selling by the piece in multiples of a
pack.
""",
    'author': 'WESEO Digital Service GmbH',
    'website': 'https://weseo.at',
    'license': 'LGPL-3',
    'depends': [
        'sale',
        'uom',
    ],
    'data': [
        'security/res_groups.xml',
        'security/ir.model.access.csv',
        'views/product_views.xml',
        'views/uom_uom_views.xml',
        'views/res_config_settings_views.xml',
        'views/sale_portal_templates.xml',
        'report/sale_report_templates.xml',
        'report/invoice_report_templates.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
