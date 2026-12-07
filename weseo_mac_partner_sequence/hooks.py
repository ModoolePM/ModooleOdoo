# -*- coding: utf-8 -*-


def post_init_hook(env):
    """Mark existing numbered companies as customers without touching their reference."""
    Partner = env['res.partner'].with_context(active_test=False)
    partners = Partner.search([
        ('parent_id', '=', False),
        ('ref', '!=', False),
        ('weseo_partner_role', '=', False),
    ])
    company_partners = env['res.company'].sudo().search([]).partner_id
    eligible = partners.filtered(lambda partner: (
        partner not in company_partners
        and not partner.user_ids
        and partner._weseo_number_is_valid(partner.ref)
    ))
    if eligible:
        eligible.write({'weseo_partner_role': 'customer'})
