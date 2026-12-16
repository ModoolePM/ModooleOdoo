# ModooleOdoo Staging

Odoo 19 copy of the MAC modules, for this branch only. MAC itself stays on Odoo 20.

- `weseo_mac_partner_sequence` — customer and supplier numbers
- `weseo_mac_reports` — quotation, order confirmation, delivery slip, invoice
- `weseo_sale_whole_units` and `weseo_website_sale_whole_units` — copy of [weseo-digital/odoo-sale-whole-units](https://github.com/weseo-digital/odoo-sale-whole-units). That repository is not changed from here.
- `skill_path` — skill tree, profile group, proof bar, strategic alert and company rewards.

On Odoo 19 the reference unit lives in Website Sale, so `weseo_sale_whole_units` depends on it. Odoo.sh reads modules from the repository root.
