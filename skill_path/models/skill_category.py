# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class SkillCategory(models.Model):
    """A branch of the skill tree. A gate skill keeps the branch closed until it is confirmed."""

    _name = 'skill.category'
    _description = 'Skill Branch'
    _order = 'sequence, name, id'
    _parent_name = 'parent_id'
    _parent_store = True

    name = fields.Char(string='Branch', required=True, translate=True)
    sequence = fields.Integer(default=10)
    parent_id = fields.Many2one(
        comodel_name='skill.category',
        string='Parent Branch',
        index=True,
        ondelete='restrict',
    )
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many(
        comodel_name='skill.category',
        inverse_name='parent_id',
        string='Child Branches',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        index='btree_not_null',
        help='Empty means the branch is shared by every company.',
    )
    department_id = fields.Many2one(
        comodel_name='hr.department',
        string='Department',
        index='btree_not_null',
        help='Empty means a company-wide branch. The home of a skill decides the lane, not this alone.',
    )
    gate_skill_id = fields.Many2one(
        comodel_name='hr.skill',
        string='Gate Skill',
        index='btree_not_null',
        help='The branch stays closed until this skill has been confirmed at the gate level.',
    )
    gate_skill_type_id = fields.Many2one(
        comodel_name='hr.skill.type',
        related='gate_skill_id.skill_type_id',
    )
    gate_level_id = fields.Many2one(
        comodel_name='hr.skill.level',
        string='Gate Level',
        domain="[('skill_type_id', '=', gate_skill_type_id)]",
        help='Empty uses the lowest level of the gate skill.',
    )
    skill_ids = fields.One2many(
        comodel_name='hr.skill',
        inverse_name='category_id',
        string='Skills',
    )

    @api.onchange('gate_skill_id')
    def _onchange_gate_skill_id(self):
        if self.gate_skill_id:
            self.gate_level_id = self.gate_skill_id._skill_path_entry_level()
        else:
            self.gate_level_id = False

    @api.constrains('parent_id')
    def _check_skill_path_parent(self):
        """A branch cannot sit under itself."""
        for category in self:
            current = category.parent_id
            seen = set()
            while current:
                if current == category or current.id in seen:
                    raise ValidationError(self.env._('A skill branch cannot be its own parent.'))
                seen.add(current.id)
                current = current.parent_id

    @api.constrains('gate_skill_id', 'gate_level_id')
    def _check_skill_path_gate_level(self):
        for category in self:
            if category.gate_level_id and category.gate_skill_id:
                if category.gate_level_id.skill_type_id != category.gate_skill_id.skill_type_id:
                    raise ValidationError(self.env._(
                        'The gate level does not belong to the gate skill.'
                    ))

    def _skill_path_is_open(self, employee):
        """Open once the gate was confirmed. A later drop does not close the branch again."""
        self.ensure_one()
        if not self.gate_skill_id:
            return True
        gate_level = self.gate_level_id or self.gate_skill_id._skill_path_entry_level()
        if not gate_level:
            return False
        history = self.env['skill.level.history'].search([
            ('employee_id', '=', employee.id),
            ('skill_id', '=', self.gate_skill_id.id),
        ])
        return any(row.level_id.level_progress >= gate_level.level_progress for row in history)

    def _skill_path_in_company(self, company):
        self.ensure_one()
        return not self.company_id or self.company_id == company

    @api.model
    def _skill_path_department_covers(self, category_department, employee_department):
        """A branch on a parent department is the child's branch too."""
        if not category_department or not employee_department:
            return False
        current = employee_department
        while current:
            if current == category_department:
                return True
            current = current.parent_id
        return False

    @api.model
    def _skill_path_lanes(self, employee):
        """Three lanes: company branches, the person's department, and skills that live elsewhere."""
        Use = self.env['skill.department.use']
        current = employee._skill_path_current_by_skill()
        history = self.env['skill.level.history'].search([
            ('employee_id', '=', employee.id),
        ]).sorted(key=lambda row: (row.date, row.id))
        history_by_skill = {}
        for row in history:
            history_by_skill.setdefault(row.skill_id.id, []).append(row)
        open_ratings = self.env['skill.rating'].search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'open'),
        ])
        open_by_skill = {rating.skill_id.id: rating for rating in open_ratings}
        side_ids = self._skill_path_side_skill_ids(employee, current)

        def node(skill):
            return self._skill_path_skill_node(
                employee, skill, current.get(skill.id), history_by_skill.get(skill.id, []),
                open_by_skill.get(skill.id),
            )

        def walk(category):
            opened = category._skill_path_is_open(employee)
            payload = {
                'id': category.id,
                'name': category.name,
                'open': opened,
                'gate': category.gate_skill_id.name or '',
            }
            if not opened:
                payload['children'] = []
                payload['skills'] = []
                return payload
            payload['skills'] = [
                node(skill) for skill in category.skill_ids.sorted(key=lambda item: (item.sequence, item.id))
                if skill.id not in side_ids and skill._skill_path_visible_for(employee.company_id)
            ]
            children = category.child_ids.filtered(
                lambda child: child._skill_path_in_company(employee.company_id)
            ).sorted(key=lambda child: (child.sequence, child.id))
            payload['children'] = [walk(child) for child in children]
            return payload

        categories = self.search([
            ('parent_id', '=', False),
            ('company_id', 'in', [False, employee.company_id.id]),
        ]).sorted(key=lambda category: (category.sequence, category.id))
        company_categories = []
        department_categories = []
        for category in categories:
            if category.department_id and not self._skill_path_department_covers(
                category.department_id, employee.department_id
            ):
                continue
            built = walk(category)
            if category.department_id:
                department_categories.append(built)
            else:
                company_categories.append(built)

        loose = self.env['hr.skill'].search([
            ('category_id', '=', False),
            ('company_id', 'in', [False, employee.company_id.id]),
        ])
        company_loose = []
        department_loose = []
        side_nodes = []
        for skill in loose:
            if not skill._skill_path_visible_for(employee.company_id):
                continue
            built = node(skill)
            if skill.id in side_ids:
                side_nodes.append(built)
                continue
            home = self._skill_path_home_department(skill, employee.company_id)
            if home and self._skill_path_department_covers(home, employee.department_id):
                department_loose.append(built)
            elif not home:
                company_loose.append(built)

        placed = self.env['hr.skill'].search([
            ('id', 'in', list(side_ids)),
            ('category_id', '!=', False),
        ])
        for skill in placed:
            if skill._skill_path_visible_for(employee.company_id):
                side_nodes.append(node(skill))

        return [
            {
                'key': 'company',
                'label': self.env._('Company-wide'),
                'categories': company_categories,
                'skills': company_loose,
            },
            {
                'key': 'department',
                'label': self.env._('Own department'),
                'categories': department_categories,
                'skills': department_loose,
            },
            {
                'key': 'other',
                'label': self.env._('Useful in other departments'),
                'categories': [],
                'skills': side_nodes,
            },
        ]

    @api.model
    def _skill_path_home_department(self, skill, company):
        home = self.env['skill.department.use'].search([
            ('skill_id', '=', skill.id),
            ('company_id', '=', company.id),
            ('use_kind', '=', 'home'),
            ('state', '=', 'active'),
        ], limit=1)
        return home.department_id

    @api.model
    def _skill_path_side_skill_ids(self, employee, current):
        """Skills that count here but live in another department, plus skills another department needs."""
        Use = self.env['skill.department.use']
        side = set()
        lines = Use.search([
            ('company_id', '=', employee.company_id.id),
            ('state', '=', 'active'),
        ])
        for skill in lines.skill_id:
            home = self._skill_path_home_department(skill, employee.company_id)
            own = lines.filtered(
                lambda row, skill=skill: row.skill_id == skill
            )._skill_path_closest(employee.department_id)
            if own and home and employee.department_id and home != employee.department_id:
                if not self._skill_path_department_covers(home, employee.department_id):
                    side.add(skill.id)
        departments = self.env['hr.department'].search([
            ('company_id', '=', employee.company_id.id),
            ('id', '!=', employee.department_id.id),
        ])
        for skill in current.values():
            skill = skill.skill_id
            for department in departments:
                line = lines.filtered(
                    lambda row, skill=skill: row.skill_id == skill
                )._skill_path_closest(department)
                if line and line.weight in ('important', 'critical'):
                    home = self._skill_path_home_department(skill, employee.company_id)
                    if not home or not self._skill_path_department_covers(home, employee.department_id):
                        side.add(skill.id)
                    break
        return side

    @api.model
    def _skill_path_skill_node(self, employee, skill, held, history_rows, open_rating):
        entry = skill._skill_path_entry_level()
        entry_progress = entry.level_progress if entry else 0
        acquired = False
        extensions = []
        previous = None
        for row in history_rows:
            progress = row.level_id.level_progress
            if acquired is False and progress >= entry_progress:
                acquired = fields.Date.to_string(row.date)
            elif acquired and previous is not None and progress > previous:
                extensions.append({
                    'date': fields.Date.to_string(row.date),
                    'level': row.level_id.name,
                })
            previous = progress
        lines = self.env['skill.department.use']._skill_path_active_lines(skill, employee.company_id)
        own = lines._skill_path_closest(employee.department_id)
        critical_line = own or lines.filtered(lambda line: not line.department_id)[:1]
        locked = self.env['skill.prerequisite']._skill_path_is_locked(employee, skill)
        levels = [{
            'id': level.id,
            'name': level.name,
            'progress': level.level_progress,
        } for level in skill.skill_type_id.skill_level_ids.sorted('level_progress')]
        return {
            'id': skill.id,
            'name': skill.name,
            'level': held.skill_level_id.name if held else '',
            'progress': held.level_progress if held else 0,
            'critical': bool(critical_line) and critical_line.weight == 'critical',
            'locked': locked,
            'requested': bool(open_rating),
            'rating_id': open_rating.id if open_rating else False,
            'acquired_on': acquired or '',
            'extensions': extensions,
            'levels': levels,
        }
