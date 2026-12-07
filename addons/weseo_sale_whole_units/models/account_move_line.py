from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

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
            if line.display_type != 'product' or not line.product_id:
                figures = (0.0, '', 0.0)
            else:
                figures = line.product_id._weseo_pack_figures(line.product_uom_id, line.price_unit)
            (
                line.x_weseo_pack_content,
                line.x_weseo_pack_unit_name,
                line.x_weseo_piece_price,
            ) = figures
