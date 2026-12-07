"""Quotation, invoice and portal show content and price per piece, and only for packs."""

from lxml import html

from odoo import Command
from odoo.tests import tagged

from .common import WholeUnitsCommon


@tagged('post_install', '-at_install', 'weseo_sale_whole_units')
class TestReports(WholeUnitsCommon):

    def _render(self, report_ref, records):
        content, _type = self.env['ir.actions.report']._render_qweb_html(report_ref, records.ids)
        return html.fromstring(content)

    @staticmethod
    def _cells(tree, name):
        return [' '.join(cell.text_content().split()) for cell in tree.xpath(f'//*[@name="{name}"]')]

    def _assert_row_widths_match_header(self, tree):
        table = tree.xpath('//table[contains(@class, "o_main_table")]')[0]
        header = sum(int(th.get('colspan', 1)) for th in table.xpath('.//thead/tr/th'))
        for row in table.xpath('.//tbody/tr'):
            # The HTML invoice repeats a section name in a cell shown on phones only.
            desktop_cells = row.xpath('./td[not(contains(@class, "d-md-none"))]')
            width = sum(int(td.get('colspan', 1)) for td in desktop_cells)
            if width < 99:
                self.assertEqual(width, header, html.tostring(row))

    def test_quotation_shows_pack_columns(self):
        order = self._order((self.sealant, 3), (self.product, 1))
        tree = self._render('sale.action_report_saleorder', order)
        self.assertEqual(self._cells(tree, 'th_weseo_pack_content'), ['Content'])
        self.assertEqual(self._cells(tree, 'th_priceunit'), ['Pack Price'])
        self.assertEqual(self._cells(tree, 'td_weseo_pack_content'), ['12 Piece', ''])
        self.assertEqual(self._cells(tree, 'td_weseo_piece_price')[0], '4.80')
        self.assertEqual(self._cells(tree, 'td_product_priceunit')[0], '57.60')

    def test_quotation_without_packs_is_standard(self):
        order = self._order((self.product, 1))
        tree = self._render('sale.action_report_saleorder', order)
        self.assertFalse(tree.xpath('//*[@name="th_weseo_pack_content"]'))
        self.assertEqual(self._cells(tree, 'th_priceunit'), ['Unit Price'])

    def test_quotation_sections_stay_aligned(self):
        order = self._order((self.sealant, 3))
        order.order_line = [
            Command.create({'display_type': 'line_section', 'name': 'Sealants', 'sequence': 1}),
            Command.create({'display_type': 'line_note', 'name': 'Note', 'sequence': 3}),
        ]
        self._assert_row_widths_match_header(self._render('sale.action_report_saleorder', order))

    def test_invoice_shows_pack_columns(self):
        order = self._order((self.sealant, 2))
        order.action_confirm()
        invoice = order._create_invoices()
        invoice.invoice_line_ids = [
            Command.create({'display_type': 'line_section', 'name': 'Sealants', 'sequence': -1}),
        ]
        tree = self._render('account.account_invoices', invoice)
        self.assertEqual(self._cells(tree, 'td_weseo_pack_content'), ['12 Piece'])
        self.assertEqual(self._cells(tree, 'td_weseo_piece_price'), ['4.80'])
        self.assertEqual(self._cells(tree, 'th_priceunit'), ['Pack Price'])
        self._assert_row_widths_match_header(tree)

    def test_portal_shows_content_and_piece_price(self):
        order = self._order((self.sealant, 3))
        content = self.env['ir.qweb']._render('sale.sale_order_portal_content', {
            'sale_order': order,
            'report_type': 'html',
        })
        tree = html.fromstring(content)
        self.assertEqual(self._cells(tree, 'weseo_pack_content'), ['12 Piece / Carton'])
        self.assertIn('4.80', self._cells(tree, 'weseo_piece_price')[0])
