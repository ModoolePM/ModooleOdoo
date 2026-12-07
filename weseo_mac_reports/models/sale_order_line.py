# -*- coding: utf-8 -*-
from odoo import models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _weseo_mac_figures(self):
        """Pieces, list price and net price the way the MAC documents print them."""
        self.ensure_one()
        content = self.x_weseo_pack_content or 0.0
        qty = self.product_uom_qty
        discount = self.discount or 0.0
        if content:
            list_price = self.x_weseo_piece_price
            pieces = qty * content
            piece_uom = self.x_weseo_pack_unit_name or ''
            packs = qty
            pack_uom = self.product_uom_id.name or ''
        else:
            list_price = self.price_unit
            pieces = qty
            piece_uom = self.product_uom_id.name or ''
            packs = 0.0
            pack_uom = ''
        return {
            'code': self.product_id.default_code or '',
            'pieces': pieces,
            'piece_uom': piece_uom,
            'packs': packs,
            'pack_uom': pack_uom,
            'list_price': list_price,
            'net_price': list_price * (1.0 - discount / 100.0),
            'taxes': self._weseo_mac_tax_labels(),
        }

    def _weseo_mac_tax_labels(self):
        self.ensure_one()
        labels = []
        for tax in self.tax_ids:
            label = tax.tax_label or ''
            labels.append(label or ('%g%%' % tax.amount))
        return ', '.join(labels)
