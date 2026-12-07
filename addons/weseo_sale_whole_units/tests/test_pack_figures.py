"""Content and price per piece of order and invoice lines."""

from odoo import Command
from odoo.tests import tagged

from .common import WholeUnitsCommon


@tagged('post_install', '-at_install', 'weseo_sale_whole_units')
class TestPackFigures(WholeUnitsCommon):

    def test_carton_line(self):
        line = self._order((self.sealant, 3)).order_line
        self.assertEqual(line.x_weseo_pack_content, 12)
        self.assertEqual(line.x_weseo_pack_unit_name, 'Piece')
        self.assertAlmostEqual(line.x_weseo_piece_price, 4.80)

    def test_pallet_line_counts_pieces_of_the_pallet(self):
        line = self._order((self.sealant, 1, self.uom_pallet)).order_line
        self.assertEqual(line.x_weseo_pack_content, 108)
        self.assertAlmostEqual(line.price_unit, 9 * 57.60)
        self.assertAlmostEqual(line.x_weseo_piece_price, 4.80)

    def test_piece_price_is_before_discount(self):
        line = self._order((self.sealant, 1)).order_line
        line.discount = 10
        self.assertAlmostEqual(line.x_weseo_piece_price, 4.80)

    def test_variants_hold_different_content(self):
        env = self.env(su=True)
        attribute = env['product.attribute'].create({
            'name': 'Size',
            'value_ids': [Command.create({'name': '310 ml'}), Command.create({'name': '600 ml'})],
        })
        template = env['product.template'].create({
            'name': 'Sealant range',
            'uom_id': self.uom_carton.id,
            'attribute_line_ids': [Command.create({
                'attribute_id': attribute.id,
                'value_ids': [Command.set(attribute.value_ids.ids)],
            })],
        })
        small, large = template.product_variant_ids
        small.base_unit_count = 12
        large.base_unit_count = 20
        self.assertEqual(small._weseo_pack_content()[0], 12)
        self.assertEqual(large._weseo_pack_content()[0], 20)

    def test_no_content_without_reference_unit(self):
        self.sealant.sudo().base_unit_count = 0
        line = self._order((self.sealant, 1)).order_line
        self.assertFalse(line.x_weseo_pack_content)
        self.assertFalse(line.x_weseo_piece_price)

    def test_no_content_when_unit_is_not_a_pack(self):
        self.product.sudo().base_unit_count = 1000
        line = self._order((self.product, 1)).order_line
        self.assertFalse(line.x_weseo_pack_content)

    def test_unit_name_defaults_to_piece(self):
        self.sealant.sudo().base_unit_id = False
        self.assertEqual(self.sealant._weseo_pack_content(), (12, 'Piece'))

    def test_invoice_line_matches_order_line(self):
        order = self._order((self.sealant, 2))
        order.action_confirm()
        invoice_line = order._create_invoices().invoice_line_ids
        self.assertEqual(invoice_line.x_weseo_pack_content, 12)
        self.assertAlmostEqual(invoice_line.x_weseo_piece_price, 4.80)
