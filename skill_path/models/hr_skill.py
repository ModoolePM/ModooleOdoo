# -*- coding: utf-8 -*-
from odoo import fields, models


class HrSkill(models.Model):
    """Company scope and the helpers the skill path uses to read one skill."""

    _inherit = 'hr.skill'

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        index='btree_not_null',
        help='Empty means the skill is shared by every company.',
    )
    category_id = fields.Many2one(
        comodel_name='skill.category',
        string='Branch',
        index='btree_not_null',
        ondelete='set null',
    )
    department_use_ids = fields.One2many(
        comodel_name='skill.department.use',
        inverse_name='skill_id',
        string='Department Uses',
    )

    def _skill_path_entry_level(self):
        """The lowest level of this skill's scale. That level opens the next branch."""
        self.ensure_one()
        levels = self.skill_type_id.skill_level_ids.sorted(
            key=lambda level: (level.level_progress, level.id)
        )
        return levels[:1]

    def _skill_path_visible_for(self, company):
        """A skill with a company set is hidden from the other companies."""
        self.ensure_one()
        return not self.company_id or self.company_id == company
