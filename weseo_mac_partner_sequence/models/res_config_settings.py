# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError

CUSTOMER_CODE = 'weseo.partner.customer'
SUPPLIER_CODE = 'weseo.partner.supplier'
MINIMUM_PARAM = 'weseo_mac_partner_sequence.minimum'
DEFAULT_MINIMUM = 100000


class ResConfigSettings(models.TransientModel):
    """Next contact numbers and the shared minimum, on general settings."""

    _inherit = 'res.config.settings'

    weseo_partner_customer_next = fields.Integer(string='Next Customer Number')
    weseo_partner_supplier_next = fields.Integer(string='Next Supplier Number')
    weseo_partner_number_minimum = fields.Integer(
        string='Minimum Number',
        config_parameter=MINIMUM_PARAM,
        default=DEFAULT_MINIMUM,
        readonly=True,
    )

    @api.model
    def get_values(self):
        res = super().get_values()
        res.update(
            weseo_partner_customer_next=self._weseo_sequence_next(CUSTOMER_CODE),
            weseo_partner_supplier_next=self._weseo_sequence_next(SUPPLIER_CODE),
        )
        return res

    def set_values(self):
        minimum = self.weseo_partner_number_minimum or DEFAULT_MINIMUM
        if minimum < DEFAULT_MINIMUM:
            raise UserError(self.env._(
                'The minimum contact number cannot be below %(minimum)s.',
                minimum=DEFAULT_MINIMUM))
        for label, number in (
            (self.env._('customer'), self.weseo_partner_customer_next),
            (self.env._('supplier'), self.weseo_partner_supplier_next),
        ):
            if number < minimum:
                raise UserError(self.env._(
                    'The next %(kind)s number must be at least %(minimum)s.',
                    kind=label, minimum=minimum))
        super().set_values()
        self._weseo_set_sequence_next(CUSTOMER_CODE, self.weseo_partner_customer_next)
        self._weseo_set_sequence_next(SUPPLIER_CODE, self.weseo_partner_supplier_next)

    @api.model
    def _weseo_sequence(self, code):
        return self.env['ir.sequence'].sudo().search([
            ('code', '=', code),
            ('company_id', '=', False),
        ], limit=1)

    @api.model
    def _weseo_sequence_next(self, code):
        sequence = self._weseo_sequence(code)
        return sequence.number_next_actual if sequence else 0

    @api.model
    def _weseo_set_sequence_next(self, code, number):
        sequence = self._weseo_sequence(code)
        if sequence and number:
            sequence.number_next_actual = number
