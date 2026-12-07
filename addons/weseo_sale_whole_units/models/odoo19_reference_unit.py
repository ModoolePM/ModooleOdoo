from odoo import api, fields, models


class ProductBaseUnit(models.Model):
    """Odoo 19 has no ``product.base.unit``. Odoo 20 keeps the reference unit there.

    This copy only. The upstream module is unchanged, and this model is not installed
    next to Website Sale: that module already defines ``base_unit_count`` on another
    model (``website.base.unit``).
    """

    _name = 'product.base.unit'
    _description = 'Reference Unit'
    _order = 'name'

    name = fields.Char(required=True, translate=True)


class ProductProduct(models.Model):
    _inherit = 'product.product'

    base_unit_count = fields.Float(
        string='Reference Unit',
        help='How many reference units one unit of this product holds. '
             '0 hides the price per piece.',
        default=0.0,
    )
    base_unit_id = fields.Many2one(
        comodel_name='product.base.unit',
        string='Custom Unit of Measure',
    )


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    base_unit_count = fields.Float(
        string='Reference Unit',
        compute='_compute_base_unit_count',
        inverse='_set_base_unit_count',
        store=True,
    )
    base_unit_id = fields.Many2one(
        comodel_name='product.base.unit',
        string='Custom Unit of Measure',
        compute='_compute_base_unit_id',
        inverse='_set_base_unit_id',
        store=True,
    )

    @api.depends('product_variant_ids', 'product_variant_ids.base_unit_count')
    def _compute_base_unit_count(self):
        self.base_unit_count = 0.0
        for template in self.filtered(lambda item: len(item.product_variant_ids) == 1):
            template.base_unit_count = template.product_variant_ids.base_unit_count

    def _set_base_unit_count(self):
        for template in self:
            if len(template.product_variant_ids) == 1:
                template.product_variant_ids.base_unit_count = template.base_unit_count

    @api.depends('product_variant_ids', 'product_variant_ids.base_unit_id')
    def _compute_base_unit_id(self):
        self.base_unit_id = False
        for template in self.filtered(lambda item: len(item.product_variant_ids) == 1):
            template.base_unit_id = template.product_variant_ids.base_unit_id

    def _set_base_unit_id(self):
        for template in self:
            if len(template.product_variant_ids) == 1:
                template.product_variant_ids.base_unit_id = template.base_unit_id


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    group_show_uom_price = fields.Boolean(
        string='Base Unit Price',
        implied_group='weseo_sale_whole_units.group_show_uom_price',
        group='base.group_user',
    )
