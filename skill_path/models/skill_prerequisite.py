# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class SkillPrerequisite(models.Model):
    """An extra skill that must already stand at a level before this one can be rated."""

    _name = 'skill.prerequisite'
    _description = 'Skill Prerequisite'
    _order = 'skill_id, id'

    skill_id = fields.Many2one(
        comodel_name='hr.skill',
        string='Skill',
        required=True,
        ondelete='cascade',
        index=True,
    )
    required_skill_id = fields.Many2one(
        comodel_name='hr.skill',
        string='Required Skill',
        required=True,
        ondelete='restrict',
        index=True,
    )
    required_skill_type_id = fields.Many2one(
        comodel_name='hr.skill.type',
        related='required_skill_id.skill_type_id',
    )
    min_level_id = fields.Many2one(
        comodel_name='hr.skill.level',
        string='Minimum Level',
        required=True,
        domain="[('skill_type_id', '=', required_skill_type_id)]",
    )

    @api.constrains('skill_id', 'required_skill_id', 'min_level_id')
    def _check_skill_path_cycle(self):
        """A chain of prerequisites cannot come back to the skill it started from."""
        for prerequisite in self:
            if prerequisite.min_level_id.skill_type_id != prerequisite.required_skill_id.skill_type_id:
                raise ValidationError(self.env._(
                    'The prerequisite level does not belong to the required skill.'
                ))
            if self._skill_path_leads_to(prerequisite.required_skill_id, prerequisite.skill_id, set()):
                raise ValidationError(self.env._('Skill prerequisites cannot form a cycle.'))

    @api.model
    def _skill_path_leads_to(self, skill, target, seen):
        if not skill:
            return False
        if skill == target:
            return True
        if skill.id in seen:
            return False
        seen.add(skill.id)
        links = self.search([('skill_id', '=', skill.id)])
        return any(
            self._skill_path_leads_to(link.required_skill_id, target, seen)
            for link in links
        )

    @api.model
    def _skill_path_is_locked(self, employee, skill):
        """Locked until every prerequisite is currently at its minimum. A category gate is separate."""
        current = employee._skill_path_current_by_skill()
        for prerequisite in self.search([('skill_id', '=', skill.id)]):
            held = current.get(prerequisite.required_skill_id.id)
            progress = held.level_progress if held else -1
            if progress < prerequisite.min_level_id.level_progress:
                return True
        return False
