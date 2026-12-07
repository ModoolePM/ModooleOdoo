from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    x_weseo_pack_content = fields.Float(
        string='Pack Content',
        compute='_compute_x_weseo_pack_figures',
        digits='Product Unit',
        help='Pieces in one unit of this line, from the reference unit of the product. '
             '0 when the product is not sold in packs.',
    )
    x_weseo_pack_unit_name = fields.Char(
        string='Pack Content Unit',
        compute='_compute_x_weseo_pack_figures',
    )
    x_weseo_piece_price = fields.Float(
        string='Price per Piece',
        compute='_compute_x_weseo_pack_figures',
        digits='Product Price',
        help='Unit price of the line divided by the pack content, before discount.',
    )

    @api.depends(
        'display_type', 'product_id', 'product_uom_id', 'price_unit',
        'product_id.base_unit_count', 'product_id.base_unit_id', 'product_id.uom_id',
    )
    def _compute_x_weseo_pack_figures(self):
        for line in self:
            if line.display_type or not line.product_id:
                figures = (0.0, '', 0.0)
            else:
                figures = line.product_id._weseo_pack_figures(line.product_uom_id, line.price_unit)
            (
                line.x_weseo_pack_content,
                line.x_weseo_pack_unit_name,
                line.x_weseo_piece_price,
            ) = figures

    def _weseo_is_whole_units_line(self):
        self.ensure_one()
        return bool(
            self.product_id
            and not self.display_type
            and not self.is_downpayment
            and not self.combo_item_id
            and self.product_uom_id.x_weseo_whole_units
        )

    def _weseo_rounded_up_qty(self):
        """The rounded quantity, or ``None`` if the line needs no rounding."""
        self.ensure_one()
        if not self._weseo_is_whole_units_line():
            return None
        qty = self.product_uom_id._weseo_round_up(self.product_uom_qty)
        if self.product_uom_id.compare(qty, self.product_uom_qty) == 0:
            return None
        return qty

    def _weseo_round_up_to_whole_units(self):
        for line in self:
            qty = line._weseo_rounded_up_qty()
            if qty is not None:
                line.product_uom_qty = qty

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._weseo_round_up_to_whole_units()
        return lines

    def write(self, vals):
        res = super().write(vals)
        if {'product_uom_qty', 'product_uom_id', 'product_id'} & vals.keys():
            self._weseo_round_up_to_whole_units()
        return res

    @api.onchange('product_uom_qty', 'product_uom_id')
    def _onchange_weseo_whole_units(self):
        qty = self._weseo_rounded_up_qty()
        if qty is None:
            return None
        self.product_uom_qty = qty
        return {
            'warning': {
                'title': self.env._('Whole units only'),
                'message': self.product_id._weseo_rounded_up_message(self.product_uom_id, qty),
            },
        }
