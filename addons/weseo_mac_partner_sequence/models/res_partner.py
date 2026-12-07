# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

ROLES = [
    ('customer', 'Customer'),
    ('supplier', 'Supplier'),
    ('both', 'Customer and Supplier'),
]

CUSTOMER_CODE = 'weseo.partner.customer'
SUPPLIER_CODE = 'weseo.partner.supplier'
MINIMUM_PARAM = 'weseo_mac_partner_sequence.minimum'
DEFAULT_MINIMUM = 100000


class ResPartner(models.Model):
    """Contact type plus customer and supplier numbers."""

    _inherit = 'res.partner'

    ref = fields.Char(string='Customer Number')
    weseo_partner_role = fields.Selection(selection=ROLES, string='Contact Type', copy=False)
    weseo_supplier_number = fields.Char(
        string='Supplier Number',
        copy=False,
        index='btree_not_null',
    )
    weseo_numbering_applies = fields.Boolean(
        compute='_compute_weseo_numbering_applies',
        export_string_translation=False,
    )

    @api.depends('parent_id', 'user_ids')
    def _compute_weseo_numbering_applies(self):
        """People under a company, users and the company's own contact stay unnumbered."""
        company_partners = self.env['res.company'].sudo().search([]).partner_id
        for partner in self:
            partner.weseo_numbering_applies = bool(
                not partner.parent_id
                and not partner.user_ids
                and partner not in company_partners
            )

    @api.model
    def default_get(self, fields_list):
        """Prefill the contact type from the sales or purchase menu that opened the form."""
        vals = super().default_get(fields_list)
        if vals.get('parent_id') or self.env.context.get('weseo_skip_partner_number'):
            return vals
        role = self._weseo_role_from_context()
        if role and 'weseo_partner_role' in fields_list:
            vals['weseo_partner_role'] = role
        return vals

    @api.model
    def _weseo_role_from_context(self):
        customer = bool(self.env.context.get('default_customer_rank'))
        supplier = bool(self.env.context.get('default_supplier_rank'))
        mode = self.env.context.get('res_partner_search_mode')
        if mode == 'customer':
            customer = True
        elif mode == 'supplier':
            supplier = True
        if customer and supplier:
            return 'both'
        if customer:
            return 'customer'
        if supplier:
            return 'supplier'
        return False

    def _weseo_role_from_ranks(self):
        """Role implied once a contact has actually been used on a document."""
        self.ensure_one()
        customer = self.customer_rank > 0
        supplier = self.supplier_rank > 0
        if customer and supplier:
            return 'both'
        if customer:
            return 'customer'
        if supplier:
            return 'supplier'
        return False

    @api.model
    def _weseo_minimum(self):
        value = self.env['ir.config_parameter'].sudo().get_param(MINIMUM_PARAM, DEFAULT_MINIMUM)
        try:
            minimum = int(value)
        except (TypeError, ValueError):
            minimum = DEFAULT_MINIMUM
        return max(minimum, DEFAULT_MINIMUM)

    @api.model
    def _weseo_number_is_valid(self, number):
        text = (number or '').strip()
        return bool(text.isdigit() and len(text) >= 6 and int(text) >= self._weseo_minimum())

    @api.model
    def _weseo_sequence(self, code):
        return self.env['ir.sequence'].sudo().search([
            ('code', '=', code),
            ('company_id', '=', False),
        ], limit=1)

    @api.model
    def _weseo_peek(self, code):
        """Next number, without drawing it. Closing the form leaves the sequence where it is."""
        sequence = self._weseo_sequence(code)
        if not sequence:
            return False
        return sequence.get_next_char(sequence.number_next_actual)

    @api.model
    def _weseo_take_number(self, code, current):
        """Draw the next number. A higher hand-typed value is kept and the sequence moves past it.

        A value that is only the preview, including one another user has since taken, is
        replaced by whatever the sequence issues now.
        """
        sequence = self._weseo_sequence(code)
        if not sequence:
            raise UserError(self.env._(
                'The contact number sequence %(code)s is missing.', code=code))
        text = (current or '').strip()
        nxt = sequence.number_next_actual
        if text.isdigit() and int(text) > nxt:
            sequence.number_next_actual = int(text) + 1
            return text.zfill(sequence.padding)
        drawn = sequence.next_by_code(code)
        if not drawn:
            raise UserError(self.env._(
                'The contact number sequence %(code)s did not return a number.', code=code))
        return drawn

    def _weseo_fill_numbers(self, vals, role):
        if vals.get('parent_id') or not role:
            return
        if role in ('customer', 'both') and not (vals.get('ref') or '').strip():
            vals['ref'] = self._weseo_peek(CUSTOMER_CODE)
        if role in ('supplier', 'both') and not (vals.get('weseo_supplier_number') or '').strip():
            vals['weseo_supplier_number'] = self._weseo_peek(SUPPLIER_CODE)
        if role in ('customer', 'both'):
            vals['ref'] = self._weseo_take_number(CUSTOMER_CODE, vals.get('ref'))
        if role in ('supplier', 'both'):
            vals['weseo_supplier_number'] = self._weseo_take_number(
                SUPPLIER_CODE, vals.get('weseo_supplier_number'))

    @api.onchange('weseo_partner_role')
    def _onchange_weseo_partner_role(self):
        """Show the next number before save. The sequence itself moves only on save."""
        if not self.weseo_numbering_applies:
            return
        if self.weseo_partner_role in ('customer', 'both') and not self.ref:
            self.ref = self._weseo_peek(CUSTOMER_CODE)
        if self.weseo_partner_role in ('supplier', 'both') and not self.weseo_supplier_number:
            self.weseo_supplier_number = self._weseo_peek(SUPPLIER_CODE)

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.context.get('weseo_skip_partner_number'):
            return super().create(vals_list)
        for vals in vals_list:
            if vals.get('parent_id'):
                vals.pop('weseo_partner_role', None)
                continue
            role = vals.get('weseo_partner_role') or self._weseo_role_from_context()
            if role and not vals.get('weseo_partner_role'):
                vals['weseo_partner_role'] = role
            if role:
                self._weseo_fill_numbers(vals, role)
        return super().create(vals_list)

    def write(self, vals):
        """Keep an assigned number, and classify a contact the first time a rank rises."""
        if vals.get('ref') == False or vals.get('ref') == '':
            if self.filtered('ref'):
                raise UserError(self.env._(
                    'A customer number stays once it has been assigned.'))
        if vals.get('weseo_supplier_number') == False or vals.get('weseo_supplier_number') == '':
            if self.filtered('weseo_supplier_number'):
                raise UserError(self.env._(
                    'A supplier number stays once it has been assigned.'))
        res = super().write(vals)
        if self.env.context.get('weseo_numbering'):
            return res
        if 'customer_rank' in vals or 'supplier_rank' in vals:
            for partner in self.filtered(lambda partner: (
                partner._weseo_numbering_applies_now() and not partner.weseo_partner_role
            )):
                role = partner._weseo_role_from_ranks()
                if role:
                    partner.with_context(weseo_numbering=True).write({
                        'weseo_partner_role': role,
                    })
        if any(key in vals for key in ('weseo_partner_role', 'customer_rank', 'supplier_rank')):
            self._weseo_ensure_numbers()
        return res

    def _weseo_numbering_applies_now(self):
        self.ensure_one()
        return self.weseo_numbering_applies and not self.env.context.get('weseo_skip_partner_number')

    def _weseo_ensure_numbers(self):
        """Add only the number the role is still missing. An existing number is left as it is."""
        for partner in self:
            if not partner._weseo_numbering_applies_now():
                continue
            role = partner.weseo_partner_role
            missing = {}
            if role in ('customer', 'both') and not partner.ref:
                missing['ref'] = partner._weseo_take_number(CUSTOMER_CODE, False)
            if role in ('supplier', 'both') and not partner.weseo_supplier_number:
                missing['weseo_supplier_number'] = partner._weseo_take_number(SUPPLIER_CODE, False)
            if missing:
                partner.with_context(weseo_numbering=True).write(missing)

    @api.constrains('ref', 'weseo_supplier_number', 'weseo_partner_role')
    def _check_weseo_numbers(self):
        """Six digits, at least the minimum, and unique across both number fields."""
        for partner in self:
            applies = partner._weseo_numbering_applies_now()
            numbers = []
            if partner.ref and (applies or partner.weseo_partner_role in ('customer', 'both')):
                numbers.append(partner.ref)
            if applies and partner.weseo_partner_role in ('customer', 'both') and not partner.ref:
                raise ValidationError(self.env._(
                    '%(partner)s needs a customer number.',
                    partner=partner.display_name))
            if partner.weseo_supplier_number:
                numbers.append(partner.weseo_supplier_number)
            elif applies and partner.weseo_partner_role in ('supplier', 'both'):
                raise ValidationError(self.env._(
                    '%(partner)s needs a supplier number.',
                    partner=partner.display_name))
            if (partner.ref and partner.weseo_supplier_number
                    and partner.ref == partner.weseo_supplier_number):
                raise ValidationError(self.env._(
                    'Customer number and supplier number on %(partner)s must differ.',
                    partner=partner.display_name))
            for number in numbers:
                if partner.weseo_partner_role and not partner._weseo_number_is_valid(number):
                    raise ValidationError(self.env._(
                        '%(number)s on %(partner)s must be at least six digits and at least %(minimum)s.',
                        number=number, partner=partner.display_name, minimum=partner._weseo_minimum()))
                taken = self.sudo().with_context(active_test=False).search([
                    ('id', '!=', partner.id),
                    '|', ('ref', '=', number), ('weseo_supplier_number', '=', number),
                ], limit=1)
                if taken:
                    raise ValidationError(self.env._(
                        'Number %(number)s is already used on %(partner)s.',
                        number=number, partner=taken.display_name))

    @api.model
    def find_or_create(self, email, assert_valid_email=False):
        """Mail-created contacts get no type and no number until someone saves the form."""
        return super(ResPartner, self.with_context(weseo_skip_partner_number=True)).find_or_create(
            email, assert_valid_email=assert_valid_email)

    def _find_or_create_from_emails(self, emails, *args, **kwargs):
        return super(ResPartner, self.with_context(weseo_skip_partner_number=True))._find_or_create_from_emails(
            emails, *args, **kwargs)
