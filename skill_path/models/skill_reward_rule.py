# -*- coding: utf-8 -*-
from odoo import fields, models

from .skill_milestone_rule import PROOF_EVENTS


class SkillRewardRule(models.Model):
    """Hangs one catalog reward on one kind of proof. The same proof grants that reward only once."""

    _name = 'skill.reward.rule'
    _description = 'Skill Reward Rule'
    _order = 'id'

    reward_id = fields.Many2one(
        comodel_name='skill.reward',
        string='Reward',
        required=True,
        ondelete='cascade',
        index=True,
    )
    event = fields.Selection(selection=PROOF_EVENTS, string='Proof', required=True)
    only_weighted = fields.Boolean(
        string='Only Important or Critical',
        help='Grant only when the department line for this skill is important or critical.',
    )
    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Department',
        help='Empty uses the person’s own department, or the company-wide line.',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        related='reward_id.company_id',
        store=True,
        index=True,
    )
    active = fields.Boolean(default=True)

    def _skill_path_apply(self, employee, log):
        """Create the missing grants for this proof. A second call does not duplicate them."""
        rules = self.search([
            ('event', '=', log.event),
            ('company_id', '=', employee.company_id.id),
        ])
        for rule in rules:
            if rule.only_weighted:
                if not log.skill_id or not self.env['skill.department.use']._skill_path_is_high(
                    employee, log.skill_id, rule.department_id
                ):
                    continue
            existing = self.env['skill.reward.grant'].search([
                ('milestone_log_id', '=', log.id),
                ('reward_id', '=', rule.reward_id.id),
            ], limit=1)
            if existing:
                continue
            state = 'granted' if rule.reward_id.kind == 'recognition' else 'proposed'
            self.env['skill.reward.grant'].create({
                'employee_id': employee.id,
                'reward_id': rule.reward_id.id,
                'state': state,
                'milestone_log_id': log.id,
                'company_id': employee.company_id.id,
            })
