# -*- coding: utf-8 -*-
from odoo import fields, models

HISTORY_SOURCES = [
    ('rating', 'Rating'),
    ('certificate', 'Certificate'),
    ('job', 'Job Change'),
    ('manual', 'Manual Proof'),
    ('skill', 'Skill Change'),
    ('correction', 'Correction'),
]


class SkillLevelHistory(models.Model):
    """One real level change: the day a skill was acquired or extended, including a downward correction."""

    _name = 'skill.level.history'
    _description = 'Skill Level History'
    _order = 'date, id'

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Employee',
        required=True,
        ondelete='cascade',
        index=True,
    )
    skill_id = fields.Many2one(
        comodel_name='hr.skill',
        string='Skill',
        required=True,
        ondelete='cascade',
        index=True,
    )
    level_id = fields.Many2one(
        comodel_name='hr.skill.level',
        string='Level',
        required=True,
        ondelete='restrict',
    )
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    source = fields.Selection(selection=HISTORY_SOURCES, string='Source', required=True, default='skill')
    rating_id = fields.Many2one(
        comodel_name='skill.rating',
        string='Rating',
        ondelete='set null',
        index='btree_not_null',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        related='employee_id.company_id',
        store=True,
        index=True,
    )
