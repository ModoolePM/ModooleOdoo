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

    def _weseo_mac_pieces(self):
        """Delivered pieces and the name of that unit.

        A pack unit such as a carton counts ``base_unit_count`` pieces. The
        delivery slip prints those pieces, the same way the quotation does.
        """
        self.ensure_one()
        qty = self._weseo_mac_qty()
        uom = self._weseo_mac_uom()
        content, unit_name = (0.0, '')
        if self.product_id:
            content, unit_name = self.product_id._weseo_pack_content()
        if not content:
            return qty, uom.name if uom else ''
        per_unit = content
        if uom and self.product_id.uom_id and uom != self.product_id.uom_id:
            per_unit = uom._compute_quantity(1.0, self.product_id.uom_id, round=False) * content
        return qty * per_unit, unit_name

    def _weseo_mac_weight(self):
        """Weight of the delivered pieces.

        The weight stored from MAC is the weight of one piece. A carton line
        therefore multiplies that weight by the number of pieces.
        """
        self.ensure_one()
        if not self.product_id:
            return 0.0
        pieces, _unit_name = self._weseo_mac_pieces()
        return (self.product_id.weight or 0.0) * pieces
