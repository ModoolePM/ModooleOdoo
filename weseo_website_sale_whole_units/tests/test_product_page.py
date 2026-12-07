"""The product page says what one pack holds, as long as every variant holds the same."""

from odoo import Command
from odoo.tests import HttpCase, tagged

from .common import WebsiteWholeUnitsCommon


@tagged('post_install', '-at_install', 'weseo_website_sale_whole_units')
class TestProductPage(HttpCase, WebsiteWholeUnitsCommon):

    def test_page_shows_pack_hint(self):
        response = self.url_open(self.sealant.product_tmpl_id.website_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('1 Carton = 12 Piece', response.text)

    def test_no_hint_when_variants_differ(self):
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
        self.assertEqual(template._weseo_pack_hint(), '')
        large.base_unit_count = 12
        self.assertEqual(template._weseo_pack_hint(), '1 Carton = 12 Piece')
