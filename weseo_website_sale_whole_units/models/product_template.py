from odoo import models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def _weseo_pack_hint(self):
        """``1 Carton = 12 Piece``, or ``''`` when the variants hold different content."""
        self.ensure_one()
        contents = {variant._weseo_pack_content() for variant in self.product_variant_ids}
        if len(contents) != 1:
            return ''
        count, unit_name = contents.pop()
        if not count:
            return ''
        return self.env._(
            '1 %(uom)s = %(count)s %(unit)s',
            uom=self.uom_id.name,
            count=f'{count:g}',
            unit=unit_name,
        )
