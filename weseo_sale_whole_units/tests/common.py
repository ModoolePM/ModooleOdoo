from odoo import Command

from odoo.addons.sale.tests.common import SaleCommon


class WholeUnitsCommon(SaleCommon):
    """A carton of 12 pieces, a pallet of 9 cartons, and a product sold by the piece."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._enable_uom()
        cls.uom_carton = cls.env['uom.uom'].create({
            'name': 'Carton',
            'x_weseo_whole_units': True,
        })
        cls.uom_pallet = cls.env['uom.uom'].create({
            'name': 'Pallet',
            'relative_factor': 9,
            'relative_uom_id': cls.uom_carton.id,
            'x_weseo_whole_units': True,
        })
        cls.base_unit_piece = cls.env['product.base.unit'].create({'name': 'Piece'})
        cls.sealant = cls.env['product.product'].create({
            'name': 'Sealant',
            'type': 'consu',
            'invoice_policy': 'order',
            'list_price': 57.60,
            'uom_id': cls.uom_carton.id,
            'uom_ids': [Command.set(cls.uom_pallet.ids)],
            'base_unit_count': 12,
            'base_unit_id': cls.base_unit_piece.id,
            'taxes_id': [Command.clear()],
        })

    def _order(self, *lines):
        """An order with one line per ``(product, qty)`` or ``(product, qty, uom)``."""
        return self.env['sale.order'].create({
            'partner_id': self.partner.id,
            # The test user is a salesman who may read his own orders only.
            'user_id': self.env.user.id,
            'order_line': [
                Command.create({
                    'product_id': product.id,
                    'product_uom_qty': qty,
                    **({'product_uom_id': uom[0].id} if uom else {}),
                })
                for product, qty, *uom in lines
            ],
        })
