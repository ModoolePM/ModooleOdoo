# -*- coding: utf-8 -*-
from odoo import models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def _weseo_mac_moves(self):
        return self.move_ids.filtered(
            lambda move: move.state != 'cancel' and (move.product_uom_qty or move.quantity)
        )

    def _weseo_mac_weight_total(self):
        return sum(self._weseo_mac_moves().mapped(lambda move: move._weseo_mac_weight()))


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _weseo_mac_qty(self):
        self.ensure_one()
        if self.picking_id.state == 'done':
            return self.quantity
        return self.product_uom_qty

    def _weseo_mac_uom(self):
        self.ensure_one()
        if 'product_uom_id' in self._fields and self.product_uom_id:
            return self.product_uom_id
        return self.product_uom

    def _weseo_mac_weight(self):
        """Weight of the delivered quantity, in the product weight unit."""
        self.ensure_one()
        if not self.product_id:
            return 0.0
        qty = self._weseo_mac_uom()._compute_quantity(
            self._weseo_mac_qty(), self.product_id.uom_id,
        )
        return (self.product_id.weight or 0.0) * qty
