# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class HrEmployee(models.Model):
    """Profile group, proof bar and the skill tree for one person."""

    _inherit = 'hr.employee'

    skill_path_level = fields.Integer(
        string='Level',
        default=1,
        copy=False,
        groups='hr.group_hr_user',
        help='How many times the proof bar has filled. This is not a skill level.',
    )
    skill_path_segment = fields.Integer(
        string='Segment',
        default=0,
        copy=False,
        groups='hr.group_hr_user',
        help='Quarters filled on the current level, from 0 to 3. The next quarter starts the following level.',
    )
    skill_path_profile_score = fields.Float(
        string='Profile Score',
        digits=(16, 2),
        copy=False,
        groups='hr.group_hr_user',
    )
    skill_path_band_id = fields.Many2one(
        comodel_name='skill.band',
        string='Group',
        copy=False,
        groups='hr.group_hr_user',
    )
    skill_path_coverage = fields.Float(
        string='Department Coverage',
        digits=(16, 2),
        copy=False,
        groups='hr.group_hr_user',
        help='Share of the important and critical skills of the own department that this person has reached.',
    )
    skill_path_other_use = fields.Text(
        string='Use for Other Departments',
        copy=False,
        groups='hr.group_hr_user',
    )
    skill_path_manual_reason = fields.Text(
        string='Manual Proof',
        copy=False,
        groups='hr.group_hr_user',
    )
    skill_path_alert_department_ids = fields.Many2many(
        comodel_name='hr.department',
        relation='skill_path_employee_alert_department_rel',
        column1='employee_id',
        column2='department_id',
        string='Alert Departments',
        copy=False,
        groups='hr.group_hr_user',
    )

    @api.model_create_multi
    def create(self, vals_list):
        employees = super().create(vals_list)
        employees._skill_path_recompute_profile()
        return employees

    def write(self, vals):
        """A job change is a proof. Odoo has no separate promotion, so the position change is the signal."""
        if self.env.context.get('skill_path_writing'):
            return super().write(vals)
        previous_jobs = {employee.id: employee.job_id.id for employee in self}
        res = super().write(vals)
        if 'department_id' in vals or 'company_id' in vals:
            self._skill_path_recompute_profile()
        if 'job_id' in vals:
            for employee in self:
                if previous_jobs.get(employee.id) != employee.job_id.id:
                    employee._skill_path_add_proof('job_change')
        return res

    @api.constrains('skill_path_level', 'skill_path_segment')
    def _check_skill_path_bar(self):
        for employee in self:
            if employee.skill_path_level < 1 or not 0 <= employee.skill_path_segment <= 3:
                raise ValidationError(self.env._('The proof bar starts at level 1 and holds four quarters.'))

    def _skill_path_current_skills(self):
        today = fields.Date.context_today(self)
        return self.employee_skill_ids.filtered(
            lambda row: not row.valid_to or row.valid_to >= today
        )

    def _skill_path_current_by_skill(self):
        best = {}
        for row in self._skill_path_current_skills():
            held = best.get(row.skill_id.id)
            if not held or row.level_progress >= held.level_progress:
                best[row.skill_id.id] = row
        return best

    def _skill_path_recompute_profile(self):
        """Weighted mean of the skills that count for this department or the whole company."""
        use_model = self.env['skill.department.use']
        band_model = self.env['skill.band']
        for employee in self:
            total = 0.0
            weight_sum = 0
            for held in employee._skill_path_current_by_skill().values():
                weight = use_model._skill_path_profile_weight(employee, held.skill_id)
                if weight is None:
                    continue
                total += held.level_progress * weight
                weight_sum += weight
            score = round(total / weight_sum, 2) if weight_sum else 0.0
            band = band_model._skill_path_for_score(score, employee.company_id)
            coverage = use_model._skill_path_coverage(employee, employee.department_id)
            others = use_model._skill_path_other_departments(employee)
            text = '\n'.join(
                '%s: %s%%' % (row['name'], row['coverage']) for row in others
            )
            employee.with_context(skill_path_writing=True).write({
                'skill_path_profile_score': score,
                'skill_path_band_id': band.id if band else False,
                'skill_path_coverage': coverage,
                'skill_path_other_use': text,
            })

    def _skill_path_add_segments(self, count):
        """Fill quarters. The quarter that does not fit starts the next level at zero."""
        self.ensure_one()
        if count <= 0:
            return
        total = (self.skill_path_level - 1) * 4 + self.skill_path_segment + count
        self.with_context(skill_path_writing=True).write({
            'skill_path_level': (total // 4) + 1,
            'skill_path_segment': total % 4,
        })

    def _skill_path_rule(self, event):
        rules = self.env['skill.milestone.rule'].search([
            ('event', '=', event),
            ('company_id', 'in', [False, self.company_id.id]),
        ])
        own = rules.filtered(lambda rule: rule.company_id == self.company_id)
        shared = rules.filtered(lambda rule: not rule.company_id)
        return (own or shared)[:1]

    def _skill_path_level_already_rewarded(self, skill, level):
        return bool(self.env['skill.milestone.log'].search_count([
            ('employee_id', '=', self.id),
            ('skill_id', '=', skill.id),
            ('level_id', '=', level.id),
            ('event', 'in', ('first_entry', 'level_up', 'certificate')),
        ]))

    def _skill_path_add_proof(self, event, skill=None, level=None, note=False, rating=None):
        """Record one proof and fill the bar unless this skill level was already counted."""
        self.ensure_one()
        rule = self._skill_path_rule(event)
        if not rule:
            return self.env['skill.milestone.log']
        if skill and level and self._skill_path_level_already_rewarded(skill, level):
            return self.env['skill.milestone.log']
        log = self.env['skill.milestone.log'].create({
            'employee_id': self.id,
            'rule_id': rule.id,
            'event': event,
            'skill_id': skill.id if skill else False,
            'level_id': level.id if level else False,
            'note': note or False,
            'rating_id': rating.id if rating else False,
        })
        self._skill_path_add_segments(rule.segments or 1)
        self.env['skill.reward.rule']._skill_path_apply(self, log)
        return log

    def _skill_path_set_skill(self, skill, level):
        """Store the level through the standard skill row, which keeps the previous one as history."""
        self.ensure_one()
        self.with_context(skill_path_allow=True).write({
            'employee_skill_ids': [(0, 0, {
                'employee_id': self.id,
                'skill_id': skill.id,
                'skill_type_id': skill.skill_type_id.id,
                'skill_level_id': level.id,
            })],
        })

    def _skill_path_branch_open(self, skill):
        """Every parent branch has to be open. A skill with no branch can be rated."""
        category = skill.category_id
        while category:
            if not category._skill_path_is_open(self):
                return False
            category = category.parent_id
        return True

    def _skill_path_check_can_set(self, skill):
        """A closed branch or an unmet prerequisite cannot be rated yet."""
        self.ensure_one()
        if not self._skill_path_branch_open(skill):
            raise UserError(self.env._(
                '%(skill)s stays closed until its branch is open.',
                skill=skill.display_name,
            ))
        if self.env['skill.prerequisite']._skill_path_is_locked(self, skill):
            raise UserError(self.env._(
                '%(skill)s stays locked until its prerequisite level is reached.',
                skill=skill.display_name,
            ))

    def _skill_path_register_level(self, employee_skill):
        """History on every real change. The bar moves only when the level is new and higher."""
        self.ensure_one()
        skill = employee_skill.skill_id
        level = employee_skill.skill_level_id
        history = self.env['skill.level.history'].search([
            ('employee_id', '=', self.id),
            ('skill_id', '=', skill.id),
        ]).sorted(key=lambda row: (row.date, row.id))
        latest = history[-1:] if history else self.env['skill.level.history']
        if latest and latest.level_id == level:
            return
        previous_progress = latest.level_id.level_progress if latest else -1
        rising = level.level_progress > previous_progress
        source = self.env.context.get('skill_path_source') or 'skill'
        if latest and not rising:
            source = 'correction'
        rating = self.env['skill.rating'].browse(self.env.context.get('skill_path_rating_id'))
        self.env['skill.level.history'].create({
            'employee_id': self.id,
            'skill_id': skill.id,
            'level_id': level.id,
            'source': source,
            'rating_id': rating.id if rating else False,
        })
        if rising and not self._skill_path_level_already_rewarded(skill, level):
            if employee_skill.is_certification:
                event = 'certificate'
            else:
                entry = skill._skill_path_entry_level()
                earlier = self.env['skill.milestone.log'].search_count([
                    ('employee_id', '=', self.id),
                    ('skill_id', '=', skill.id),
                    ('event', 'in', ('first_entry', 'level_up', 'certificate')),
                ])
                event = 'first_entry' if not earlier and entry and level == entry else 'level_up'
            self._skill_path_add_proof(
                event,
                skill=skill,
                level=level,
                rating=rating if rating else None,
            )
        self.env['skill.alert']._skill_path_sync(self, skill)
        self._skill_path_recompute_profile()

    def _skill_path_notify_alert(self, use):
        """Tell HR and the manager of the department the line belongs to. Name both departments."""
        self.ensure_one()
        home = self.department_id
        other = use.department_id
        if other and home and other != home:
            body = self.env._(
                '%(employee)s reached %(skill)s for %(other)s. They work in %(home)s.',
                employee=self.name,
                skill=use.skill_id.name,
                other=other.display_name,
                home=home.display_name,
            )
        elif other:
            body = self.env._(
                '%(employee)s reached %(skill)s for %(other)s.',
                employee=self.name,
                skill=use.skill_id.name,
                other=other.display_name,
            )
        else:
            body = self.env._(
                '%(employee)s reached the company-wide skill %(skill)s.',
                employee=self.name,
                skill=use.skill_id.name,
            )
        self.message_post(body=body, subtype_xmlid='mail.mt_note')
        if other:
            self.with_context(skill_path_writing=True).write({
                'skill_path_alert_department_ids': [(4, other.id)],
            })
        users = self.env.ref('hr.group_hr_user').user_ids.filtered(
            lambda hr_user: not hr_user.share and self.company_id in hr_user.company_ids
        )
        manager = other.manager_id.user_id if other else self.env['res.users']
        if manager:
            users |= manager
        for hr_user in users:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                summary=self.env._('Strategic skill reached'),
                note=body,
                user_id=hr_user.id,
            )

    def _skill_path_check_rater(self, user):
        """The direct manager rates at once. HR may correct anyone except by confirming their own row."""
        self.ensure_one()
        if self.user_id == user:
            raise UserError(self.env._('You cannot confirm your own skill.'))
        if user.has_group('hr.group_hr_user') or self.parent_id.user_id == user:
            return
        raise UserError(self.env._('Only the direct manager or HR can confirm a skill.'))

    def _skill_path_check_viewer(self, user):
        """The person, their manager, HR, and the manager of a department that was alerted."""
        self.ensure_one()
        if user.has_group('hr.group_hr_user'):
            return
        if self.user_id == user or self.parent_id.user_id == user:
            return
        managers = self.sudo().skill_path_alert_department_ids.manager_id.user_id
        if user in managers:
            return
        raise AccessError(self.env._('You cannot open this skill path.'))

    def _skill_path_tree_data(self):
        self.ensure_one()
        others = self.env['skill.department.use']._skill_path_other_departments(self)
        band = self.skill_path_band_id
        return {
            'employee': {'id': self.id, 'name': self.name},
            'level': self.skill_path_level,
            'segment': self.skill_path_segment,
            'profile_score': self.skill_path_profile_score,
            'band': band.name if band else '',
            'coverage': self.skill_path_coverage,
            'other_departments': others,
            'lanes': self.env['skill.category']._skill_path_lanes(self),
        }

    @api.model
    def _skill_path_employee_for_user(self, user):
        """Own employee. hr.employee is not readable by a normal user, so the link is read as superuser."""
        return user.sudo().employee_ids.filtered(
            lambda employee: employee.company_id == user.env.company
        )[:1]

    @api.model
    def skill_path_tree(self, employee_id=False):
        """The three lanes for one person the current user is allowed to see."""
        user = self.env.user
        if employee_id:
            employee = self.sudo().browse(int(employee_id)).exists()
        else:
            employee = self._skill_path_employee_for_user(user)
        if not employee:
            raise UserError(self.env._('No employee is linked to your user.'))
        employee._skill_path_check_viewer(user)
        data = employee._skill_path_tree_data()
        data['can_request'] = employee.user_id == user
        data['can_rate'] = bool(
            employee.user_id != user
            and (user.has_group('hr.group_hr_user') or employee.parent_id.user_id == user)
        )
        return data

    @api.model
    def skill_path_team(self):
        """People this user may open: themselves, direct reports, alerted people, and for HR the company."""
        user = self.env.user
        employees = user.sudo().employee_ids
        employees |= employees.child_ids
        if user.has_group('hr.group_hr_user'):
            employees |= self.sudo().search([('company_id', 'in', self.env.companies.ids)])
        else:
            employees |= self.sudo().search([
                ('skill_path_alert_department_ids.manager_id.user_id', '=', user.id),
            ])
        return [{
            'id': employee.id,
            'name': employee.name,
        } for employee in employees.sorted(key=lambda employee: (employee.name or '', employee.id))]

    @api.model
    def skill_path_request(self, skill_id, level_id, reason):
        """The person's request. It does not change the stored skill."""
        user = self.env.user
        employee = self._skill_path_employee_for_user(user)
        if not employee:
            raise UserError(self.env._('No employee is linked to your user.'))
        skill = self.env['hr.skill'].browse(int(skill_id)).exists()
        level = self.env['hr.skill.level'].browse(int(level_id)).exists()
        if not skill or not level:
            raise UserError(self.env._('Choose a skill and a level.'))
        if not (reason or '').strip():
            raise UserError(self.env._('Describe what you showed.'))
        employee._skill_path_check_can_set(skill)
        rating = self.env['skill.rating'].sudo().create({
            'employee_id': employee.id,
            'skill_id': skill.id,
            'requested_level_id': level.id,
            'reason': reason.strip(),
            'requester_id': user.id,
            'state': 'open',
        })
        return rating.id

    @api.model
    def skill_path_rate(self, employee_id, skill_id, level_id, reason):
        """A direct rating by the manager or by HR. It applies as soon as it is confirmed."""
        user = self.env.user
        employee = self.sudo().browse(int(employee_id)).exists()
        if not employee:
            raise UserError(self.env._('Choose a person.'))
        employee._skill_path_check_rater(user)
        skill = self.env['hr.skill'].browse(int(skill_id)).exists()
        level = self.env['hr.skill.level'].browse(int(level_id)).exists()
        if not skill or not level:
            raise UserError(self.env._('Choose a skill and a level.'))
        if not (reason or '').strip():
            raise UserError(self.env._('Describe what was shown.'))
        employee._skill_path_check_can_set(skill)
        rating = self.env['skill.rating'].sudo().create({
            'employee_id': employee.id,
            'skill_id': skill.id,
            'requested_level_id': level.id,
            'confirmed_level_id': level.id,
            'reason': reason.strip(),
            'requester_id': user.id,
            'state': 'open',
        })
        rating.with_user(user).action_confirm()
        return rating.id

    @api.model
    def skill_path_manual(self, employee_id, reason):
        """One manual proof, with a reason, from the manager or from HR."""
        user = self.env.user
        employee = self.sudo().browse(int(employee_id)).exists()
        if not employee:
            raise UserError(self.env._('Choose a person.'))
        employee._skill_path_check_rater(user)
        if not (reason or '').strip():
            raise UserError(self.env._('A manual proof needs a reason.'))
        employee._skill_path_add_proof('manual', note=reason.strip())
        return True

    def action_skill_path_manual(self):
        """The button on the employee form. The reason is the text next to it."""
        for employee in self:
            employee.skill_path_manual(employee.id, employee.skill_path_manual_reason or '')
            employee.with_context(skill_path_writing=True).write({
                'skill_path_manual_reason': False,
            })
