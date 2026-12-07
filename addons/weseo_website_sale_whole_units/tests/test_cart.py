"""The cart rounds up to whole packs and tells the customer why the quantity changed."""

from lxml import html

from odoo.tests import tagged

from .common import WebsiteWholeUnitsCommon


@tagged('post_install', '-at_install', 'weseo_website_sale_whole_units')
class TestCart(WebsiteWholeUnitsCommon):

    def _sealant_line(self, cart):
        return cart.order_line.filtered(lambda line: line.product_id == self.sealant)

    def test_add_rounds_up_and_says_so(self):
        with self.mock_request() as request:
            request.env.website._create_cart()
            result = request.cart._cart_add(product_id=self.sealant.id, quantity=2.5)
            self.assertEqual(self._sealant_line(request.cart).product_uom_qty, 3.0)
        self.assertIn('rounded up to 3', result['warning'])

    def test_update_rounds_up_and_says_so(self):
        with self.mock_request() as request:
            request.env.website._create_cart()
            request.cart._cart_add(product_id=self.sealant.id, quantity=1)
            line = self._sealant_line(request.cart)
            result = request.cart._cart_update_line_quantity(line.id, 1.2)
            self.assertEqual(line.product_uom_qty, 2.0)
        self.assertIn('rounded up to 2', result['warning'])

    def test_whole_quantity_brings_no_message(self):
        with self.mock_request() as request:
            request.env.website._create_cart()
            result = request.cart._cart_add(product_id=self.sealant.id, quantity=2)
            self.assertEqual(self._sealant_line(request.cart).product_uom_qty, 2.0)
        self.assertFalse(result['warning'])

    def test_cart_line_says_what_a_pack_holds(self):
        with self.mock_request() as request:
            request.env.website._create_cart()
            request.cart._cart_add(product_id=self.sealant.id, quantity=1)
            content = request.env['ir.qweb']._render(
                'website_sale.cart_line_description_following_lines',
                {'line': self._sealant_line(request.cart)},
            )
        hint = html.fromstring(f'<div>{content}</div>').xpath('//*[@name="weseo_pack_content"]')
        self.assertEqual(' '.join(hint[0].text_content().split()), '12 Piece / Carton')
