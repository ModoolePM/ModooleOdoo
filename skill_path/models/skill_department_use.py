# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

USE_KINDS = [
    ('home', 'Home'),
    ('also', 'Also Useful'),
]

WEIGHTS = [
    ('useful', 'Useful'),
    ('important', 'Important'),
    ('critical', 'Critical'),
]

WEIGHT_VALUE = {
    'useful': 1,
    'important': 2,
    'critical': 3,
}

USE_STATES = [
    ('suggested', 'Suggested'),
    ('active', 'In Use'),
]


class SkillDepartmentUse(models.Model):
    """One skill, linked to a department, with that department's own weight and minimum."""

    _name = 'skill.department.use'
    _description = 'Skill Department Use'
    _order = 'skill_id, department_id, id'

    skill_id = fields.Many2one(
        comodel_name='hr.skill',
        string='Skill',
        required=True,
        ondelete='cascade',
        index=True,
    )
    skill_type_id = fields.Many2one(
        comodel_name='hr.skill.type',
        related='skill_id.skill_type_id',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Department',
        index='btree_not_null',
        domain="[('company_id', '=', company_id)]",
        help='Empty means the skill counts for the whole company.',
    )
    use_kind = fields.Selection(
        selection=USE_KINDS,
        string='Kind',
        required=True,
        default='home',
    )
    weight = fields.Selection(
        selection=WEIGHTS,
        string='Weight',
        required=True,
        default='useful',
    )
    min_level_id = fields.Many2one(
        comodel_name='hr.skill.level',
        string='Minimum Level',
        domain="[('skill_type_id', '=', skill_type_id)]",
        help='The level this department treats as reached. Empty uses the lowest level of the scale.',
    )
    notify = fields.Boolean(
        string='Notify',
        help="Tell HR and this department's manager the first time someone reaches the minimum.",
    )
    state = fields.Selection(
        selection=USE_STATES,
        string='Status',
        required=True,
        default='active',
        copy=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        """A department manager may only suggest a further use. HR puts the line in use."""
        is_hr = self.env.su or self.env.user.has_group('hr.group_hr_user')
        for vals in vals_list:
            if is_hr:
                vals.setdefault('state', 'active')
                continue
            if vals.get('use_kind', 'home') == 'home':
                raise UserError(self.env._('Only HR can set the home department of a skill.'))
            vals['state'] = 'suggested'
            vals['use_kind'] = 'also'
        return super().create(vals_list)

    def _skill_path_weight_value(self):
        self.ensure_one()
        return WEIGHT_VALUE[self.weight]

    def _skill_path_minimum_progress(self):
        """The progress this line treats as reached."""
        self.ensure_one()
        if self.min_level_id:
            return self.min_level_id.level_progress
        entry = self.skill_id._skill_path_entry_level()
        return entry.level_progress if entry else 0

    def _skill_path_closest(self, department):
        """The line on this department, or on the nearest parent. A direct line wins."""
        if not department:
            return self.browse()
        best = self.browse()
        best_depth = None
        for line in self:
            if not line.department_id:
                continue
            depth = 0
            current = department
            found = None
            while current:
                if current == line.department_id:
                    found = depth
                    break
                current = current.parent_id
                depth += 1
            if found is None:
                continue
            if best_depth is None or found < best_depth:
                best = line
                best_depth = found
        return best

    @api.constrains('skill_id', 'company_id', 'department_id', 'use_kind', 'state')
    def _check_skill_path_lines(self):
        """One home per skill and company, and one line per department."""
        for line in self:
            same_department = self.search_count([
                ('id', '!=', line.id),
                ('skill_id', '=', line.skill_id.id),
                ('company_id', '=', line.company_id.id),
                ('department_id', '=', line.department_id.id),
            ])
            if same_department:
                raise ValidationError(self.env._(
                    'The skill %(skill)s already has a line for this department.',
                    skill=line.skill_id.display_name,
                ))
            if line.use_kind == 'home' and line.state == 'active':
                other_home = self.search_count([
                    ('id', '!=', line.id),
                    ('skill_id', '=', line.skill_id.id),
                    ('company_id', '=', line.company_id.id),
                    ('use_kind', '=', 'home'),
                    ('state', '=', 'active'),
                ])
                if other_home:
                    raise ValidationError(self.env._(
                        'The skill %(skill)s can have only one home in this company.',
                        skill=line.skill_id.display_name,
                    ))

    def _skill_path_active_lines(self, skill, company):
        return self.search([
            ('skill_id', '=', skill.id),
            ('company_id', '=', company.id),
            ('state', '=', 'active'),
        ])

    @api.model
    def _skill_path_profile_weight(self, employee, skill):
        """Weight for the person's group, or None when the skill belongs only to other departments.

        A skill with no line counts as 1, so a group exists before HR maintains departments.
        """
        if not skill._skill_path_visible_for(employee.company_id):
            return None
        lines = self._skill_path_active_lines(skill, employee.company_id)
        if not lines:
            return 1
        own = lines._skill_path_closest(employee.department_id)
        if own:
            return own._skill_path_weight_value()
        company_wide = lines.filtered(lambda line: not line.department_id)[:1]
        if company_wide:
            return company_wide._skill_path_weight_value()
        return None

    @api.model
    def _skill_path_is_high(self, employee, skill, department=None):
        """True when the line that counts here is important or critical."""
        lines = self._skill_path_active_lines(skill, employee.company_id)
        target = department or employee.department_id
        line = lines._skill_path_closest(target) if target else self.browse()
        if not line:
            line = lines.filtered(lambda row: not row.department_id)[:1]
        return bool(line) and line.weight in ('important', 'critical')

    @api.model
    def _skill_path_coverage(self, employee, department):
        """Share of important or critical skills of this department that the person has reached."""
        if not department:
            return 0.0
        lines = self.search([
            ('company_id', '=', employee.company_id.id),
            ('state', '=', 'active'),
        ])
        current = employee._skill_path_current_by_skill()
        seen = set()
        total = 0
        met = 0
        for skill in lines.skill_id:
            if skill.id in seen or not skill._skill_path_visible_for(employee.company_id):
                continue
            seen.add(skill.id)
            line = lines.filtered(lambda row, skill=skill: row.skill_id == skill)._skill_path_closest(department)
            if not line or line.weight not in ('important', 'critical'):
                continue
            total += 1
            held = current.get(skill.id)
            if held and held.level_progress >= line._skill_path_minimum_progress():
                met += 1
        if not total:
            return 0.0
        return round(100.0 * met / total, 2)

    @api.model
    def _skill_path_other_departments(self, employee):
        """Coverage of every other department. This list is not a second group."""
        departments = self.env['hr.department'].search([
            ('company_id', '=', employee.company_id.id),
            ('id', '!=', employee.department_id.id),
        ])
        rows = []
        for department in departments:
            lines = self.search([
                ('company_id', '=', employee.company_id.id),
                ('state', '=', 'active'),
            ])
            has_target = False
            for skill in lines.skill_id:
                line = lines.filtered(lambda row, skill=skill: row.skill_id == skill)._skill_path_closest(department)
                if line and line.weight in ('important', 'critical'):
                    has_target = True
                    break
            if not has_target:
                continue
            rows.append({
                'id': department.id,
                'name': department.name,
                'coverage': self._skill_path_coverage(employee, department),
            })
        return rows
