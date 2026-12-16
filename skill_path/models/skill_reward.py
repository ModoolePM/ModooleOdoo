# -*- coding: utf-8 -*-
from odoo import fields, models

REWARD_KINDS = [
    ('recognition', 'Recognition'),
    ('valued', 'With Value'),
]


class SkillReward(models.Model):
    """A reward the company defined. Nothing here has a price until the company writes one."""

    _name = 'skill.reward'
    _description = 'Skill Reward'
    _order = 'name, id'

    name = fields.Char(string='Reward', required=True, translate=True)
    kind = fields.Selection(selection=REWARD_KINDS, string='Kind', required=True, default='recognition')
    notice = fields.Text(
        string='Message',
        translate=True,
        help='The text the person receives when the reward is granted.',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    rule_ids = fields.One2many(
        comodel_name='skill.reward.rule',
        inverse_name='reward_id',
        string='Rules',
    )
