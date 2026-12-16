# -*- coding: utf-8 -*-


def post_init_hook(env):
    """Fill the group on employees that already exist, so the card is not blank."""
    env['hr.employee'].search([])._skill_path_recompute_profile()
