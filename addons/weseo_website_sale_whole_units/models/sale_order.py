from odoo import models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _verify_updated_quantity(self, order_line, product_id, new_qty, uom_id, **kwargs):
        """Round the requested quantity up and tell the customer.

        The order line would round on save anyway; doing it here as well puts the
        quantity into the cart's answer, so the customer sees why it changed.
        """
        new_qty, warning = super()._verify_updated_quantity(
            order_line, product_id, new_qty, uom_id, **kwargs,
        )
        uom = self.env['uom.uom'].browse(uom_id)
        if not uom or new_qty <= 0:
            return new_qty, warning
        rounded = uom._weseo_round_up(new_qty)
        if uom.compare(rounded, new_qty) == 0:
            return new_qty, warning
        product = self.env['product.product'].browse(product_id)
        message = product._weseo_rounded_up_message(uom, rounded)
        return rounded, ' '.join(filter(None, [warning, message]))
