from odoo import fields, models
from odoo.tools import float_round


class UomUom(models.Model):
    _inherit = 'uom.uom'

    x_weseo_whole_units = fields.Boolean(
        string='Whole Units Only',
        help='Quotation and order lines in this unit are rounded up to a whole '
             'number: 2.5 becomes 3. Use it for packs such as cartons, crates or '
             'pallets that are never opened for a sale.',
    )

    def _weseo_round_up(self, qty):
        """Round ``qty`` up to a whole number if this unit is sold in whole units.

        The value is first rounded to the *Product Unit* precision, the precision it is
        stored with: without that, float noise such as 3.0000000001 would become 4.
        """
        self.ensure_one()
        if not self.x_weseo_whole_units or not qty:
            return qty
        return float_round(self.round(qty), precision_digits=0, rounding_method='UP')
