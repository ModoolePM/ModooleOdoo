# -*- coding: utf-8 -*-
from odoo import fields, models

PROOF_EVENTS = [
    ('first_entry', 'First Entry Level'),
    ('level_up', 'Level Up'),
    ('certificate', 'Certificate'),
    ('job_change', 'Job Change'),
    ('manual', 'Manual Proof'),
]


class SkillMilestoneRule(models.Model):
    """Which proofs fill the bar, and by how many quarters. The company can turn each one off."""

    _name = 'skill.milestone.rule'
    _description = 'Skill Proof Rule'
    _order = 'sequence, id'

    name = fields.Char(string='Proof', required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    event = fields.Selection(selection=PROOF_EVENTS, string='Event', required=True)
    segments = fields.Integer(
        string='Quarters',
        default=1,
        required=True,
        help='How many quarters of the bar this proof fills. Four quarters roll the level.',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        index='btree_not_null',
        help='Empty means the rule is shared. A company rule wins over the shared one.',
    )
