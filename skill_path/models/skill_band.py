# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SkillBand(models.Model):
    """A renameable band for the person's profile score. It is not a performance grade."""

    _name = 'skill.band'
    _description = 'Skill Profile Band'
    _order = 'sequence, min_score, id'

    name = fields.Char(string='Group', required=True, translate=True)
    sequence = fields.Integer(default=10)
    min_score = fields.Float(string='From', required=True)
    max_score = fields.Float(string='To', required=True)
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        index='btree_not_null',
        help='Empty means the band is shared. A company band wins when both match.',
    )

    @api.model
    def _skill_path_for_score(self, score, company):
        """The band that contains this score, preferring one that belongs to the company."""
        bands = self.search([
            ('min_score', '<=', score),
            ('max_score', '>=', score),
            ('company_id', 'in', [False, company.id if company else False]),
        ])
        own = bands.filtered(lambda band: company and band.company_id == company)
        shared = bands.filtered(lambda band: not band.company_id)
        return (own or shared).sorted(key=lambda band: (band.sequence, band.id))[:1]
