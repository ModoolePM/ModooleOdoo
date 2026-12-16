# -*- coding: utf-8 -*-
from odoo import fields, models

from .skill_milestone_rule import PROOF_EVENTS


class SkillMilestoneLog(models.Model):
    """One proof that filled the bar, or was recorded without a quarter because that level was already counted."""

    _name = 'skill.milestone.log'
    _description = 'Skill Proof'
    _order = 'date desc, id desc'

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Employee',
        required=True,
        ondelete='cascade',
        index=True,
    )
    rule_id = fields.Many2one(
        comodel_name='skill.milestone.rule',
        string='Rule',
        required=True,
        ondelete='restrict',
    )
    event = fields.Selection(selection=PROOF_EVENTS, string='Event', required=True)
    skill_id = fields.Many2one(
        comodel_name='hr.skill',
        string='Skill',
        ondelete='cascade',
        index='btree_not_null',
    )
    level_id = fields.Many2one(
        comodel_name='hr.skill.level',
        string='Level',
        ondelete='restrict',
    )
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    note = fields.Text(string='Note')
    rating_id = fields.Many2one(
        comodel_name='skill.rating',
        string='Rating',
        ondelete='set null',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        related='employee_id.company_id',
        store=True,
        index=True,
    )
