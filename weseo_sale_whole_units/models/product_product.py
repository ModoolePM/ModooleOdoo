from odoo import models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def _weseo_pack_content(self):
        """Return ``(count, unit name)`` of what one unit of the product holds.

        ``(0.0, '')`` when the product's unit is not a pack or no content is set. Every
        figure of this module is read through here; override it to take the content from
        another field and keep the reference unit free for a legal base price.
        """
        self.ensure_one()
        if not self.uom_id.x_weseo_whole_units or not self.base_unit_count:
            return 0.0, ''
        return self.base_unit_count, self.base_unit_id.sudo().name or self.env._('Piece')

    def _weseo_pack_figures(self, line_uom, price_unit):
        """Return ``(content, unit name, price per piece)`` for a line in ``line_uom``.

        The content is counted per unit of the line, so a line in pallets holds the
        pieces of a whole pallet and its unit price, the pallet price, is divided by them.
        """
        self.ensure_one()
        count, unit_name = self._weseo_pack_content()
        if not count:
            return 0.0, '', 0.0
        content = count
        if line_uom and line_uom != self.uom_id:
            content = line_uom._compute_quantity(1.0, self.uom_id, round=False) * count
        return content, unit_name, price_unit / content

    def _weseo_rounded_up_message(self, uom, qty):
        self.ensure_one()
        return self.env._(
            '%(product)s is sold in whole units (%(uom)s) only. '
            'The quantity was rounded up to %(qty)s.',
            product=self.display_name,
            uom=uom.name,
            qty=f'{qty:g}',
        )
