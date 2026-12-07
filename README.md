# ModooleOdoo Staging

Odoo 19 copy of the MAC modules, for this branch only. MAC itself stays on Odoo 20.

- `weseo_mac_partner_sequence` — customer and supplier numbers
- `weseo_mac_reports` — quotation, order confirmation, delivery slip, invoice
- `weseo_sale_whole_units` and `weseo_website_sale_whole_units` — copy of [weseo-digital/odoo-sale-whole-units](https://github.com/weseo-digital/odoo-sale-whole-units). That repository is not changed from here.

The sales module was installed on Odoo 19. The shop module stays uninstalled unless Website Sale is installed, and that combination is not supported by this copy: Odoo 19 keeps the reference unit on the shop, Odoo 20 keeps it on the product.
