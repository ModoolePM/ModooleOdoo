from odoo import Command

from odoo.addons.website_sale.tests.common import WebsiteSaleCommon


class WebsiteWholeUnitsCommon(WebsiteSaleCommon):
    """A published sealant sold by the carton of 12 pieces."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # A database that installs this module may already limit the shop to logged-in
        # buyers; the page tests browse as the public user.
        cls.website.ecommerce_access = 'everyone'
        cls.uom_carton = cls.env['uom.uom'].create({
            'name': 'Carton',
            'x_weseo_whole_units': True,
        })
        cls.sealant = cls.env['product.product'].create({
            'name': 'Sealant',
            'type': 'consu',
            'list_price': 57.60,
            'uom_id': cls.uom_carton.id,
            'base_unit_count': 12,
            'base_unit_id': cls.env['product.base.unit'].create({'name': 'Piece'}).id,
            'taxes_id': [Command.clear()],
            'website_published': True,
        })
