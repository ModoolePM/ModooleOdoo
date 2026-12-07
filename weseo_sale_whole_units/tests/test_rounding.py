"""Lines in a whole-units unit are rounded up, on every path that writes a quantity."""

from odoo import Command
from odoo.tests import Form, tagged

from .common import WholeUnitsCommon


@tagged('post_install', '-at_install', 'weseo_sale_whole_units')
class TestRounding(WholeUnitsCommon):

    def test_fraction_rounds_up(self):
        order = self._order((self.sealant, 2.5), (self.sealant, 0.2), (self.sealant, 2.01))
        self.assertEqual(order.order_line.mapped('product_uom_qty'), [3.0, 1.0, 3.0])

    def test_whole_number_and_float_noise_stay(self):
        order = self._order((self.sealant, 3.0), (self.sealant, 3.0000000001))
        self.assertEqual(order.order_line.mapped('product_uom_qty'), [3.0, 3.0])

    def test_zero_stays_zero(self):
        order = self._order((self.sealant, 0.0))
        self.assertEqual(order.order_line.product_uom_qty, 0.0)

    def test_pallet_line_rounds_in_pallets(self):
        order = self._order((self.sealant, 1.5, self.uom_pallet))
        self.assertEqual(order.order_line.product_uom_id, self.uom_pallet)
        self.assertEqual(order.order_line.product_uom_qty, 2.0)

    def test_unit_without_flag_is_left_alone(self):
        order = self._order((self.product, 2.5))
        self.assertEqual(order.order_line.product_uom_qty, 2.5)

    def test_write_rounds(self):
        order = self._order((self.sealant, 2.0))
        order.order_line.product_uom_qty = 4.2
        self.assertEqual(order.order_line.product_uom_qty, 5.0)

    def test_confirmed_order_rounds(self):
        order = self._order((self.sealant, 2.0))
        order.action_confirm()
        order.order_line.product_uom_qty = 2.5
        self.assertEqual(order.order_line.product_uom_qty, 3.0)

    def test_switching_product_rounds(self):
        order = self._order((self.product, 1.5))
        order.order_line.write({'product_id': self.sealant.id})
        self.assertEqual(order.order_line.product_uom_id, self.uom_carton)
        self.assertEqual(order.order_line.product_uom_qty, 2.0)

    def test_section_and_note_lines_are_left_alone(self):
        order = self._order((self.sealant, 1.0))
        order.order_line = [
            Command.create({'display_type': 'line_section', 'name': 'Section'}),
            Command.create({'display_type': 'line_note', 'name': 'Note'}),
        ]
        self.assertEqual(len(order.order_line), 3)

    def test_price_follows_rounded_quantity(self):
        order = self._order((self.sealant, 2.5))
        self.assertAlmostEqual(order.order_line.price_subtotal, 3 * 57.60)

    def test_form_rounds_while_typing(self):
        with Form(self.env['sale.order']) as order_form:
            order_form.partner_id = self.partner
            with order_form.order_line.new() as line:
                line.product_id = self.sealant
                with self.assertLogs('odoo.tests.form.onchange', 'WARNING') as notice:
                    line.product_uom_qty = 2.5
                self.assertEqual(line.product_uom_qty, 3.0)
        self.assertIn('rounded up to 3', notice.output[0])
