# -*- coding: utf-8 -*-
from odoo.tests import Form, TransactionCase, tagged
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command


@tagged('post_install', '-at_install')
class TestSkillPath(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company

    def _skill_type(self, name, levels, skills):
        with Form(self.env['hr.skill.type']) as skill_form:
            skill_form.name = name
            for skill_name in skills:
                with skill_form.skill_ids.new() as skill:
                    skill.name = skill_name
            for level_name, progress in levels:
                with skill_form.skill_level_ids.new() as level:
                    level.name = level_name
                    level.level_progress = progress
            skill_type = skill_form.save()
        return skill_type

    def _level(self, skill_type, name):
        return skill_type.skill_level_ids.filtered(lambda level: level.name == name)

    def _skill(self, skill_type, name):
        return skill_type.skill_ids.filtered(lambda skill: skill.name == name)

    def _employee(self, name, department=None, parent=None, user=None):
        vals = {'name': name, 'company_id': self.company.id}
        if department:
            vals['department_id'] = department.id
        if parent:
            vals['parent_id'] = parent.id
        if user:
            vals['user_id'] = user.id
        return self.env['hr.employee'].create(vals)

    def _user(self, login):
        return self.env['res.users'].with_context(no_reset_password=True).create({
            'name': login,
            'login': login,
            'email': '%s@example.com' % login,
            'company_id': self.company.id,
            'company_ids': [Command.set([self.company.id])],
            'group_ids': [Command.set([self.env.ref('base.group_user').id])],
        })

    def _category_named(self, tree, name):
        def walk(categories):
            for category in categories:
                if category['name'] == name:
                    return category
                found = walk(category.get('children') or [])
                if found:
                    return found
            return None
        for lane in tree['lanes']:
            found = walk(lane['categories'])
            if found:
                return found
        return None

    def _skill_named(self, category, name):
        for skill in category.get('skills') or []:
            if skill['name'] == name:
                return skill
        return None

    def test_band_edges(self):
        skill_type = self._skill_type('Bands', [
            ('24', 24), ('25', 25), ('49', 49), ('50', 50),
            ('74', 74), ('75', 75), ('89', 89), ('90', 90), ('100', 100),
        ], ['Gauge'])
        skill = self._skill(skill_type, 'Gauge')
        employee = self._employee('Band Person')
        self.assertEqual(employee.skill_path_band_id.name, 'Entry')
        expected = {
            24: 'Entry',
            25: 'Developing',
            49: 'Developing',
            50: 'Solid',
            74: 'Solid',
            75: 'Strong',
            89: 'Strong',
            90: 'Distinctive',
            100: 'Distinctive',
        }
        for progress, band_name in expected.items():
            employee._skill_path_set_skill(skill, self._level(skill_type, str(progress)))
            self.assertEqual(employee.skill_path_profile_score, progress)
            self.assertEqual(employee.skill_path_band_id.name, band_name)

    def test_weights_use_own_department_and_company_only(self):
        skill_type = self._skill_type('Weights', [('Mid', 50), ('High', 100)], ['Own', 'Wide', 'Foreign'])
        home = self.env['hr.department'].create({'name': 'Weights Home'})
        other = self.env['hr.department'].create({'name': 'Weights Other'})
        employee = self._employee('Weight Person', home)
        own = self._skill(skill_type, 'Own')
        wide = self._skill(skill_type, 'Wide')
        foreign = self._skill(skill_type, 'Foreign')
        self.env['skill.department.use'].create([
            {
                'skill_id': own.id,
                'department_id': home.id,
                'use_kind': 'home',
                'weight': 'critical',
                'company_id': self.company.id,
            },
            {
                'skill_id': wide.id,
                'use_kind': 'home',
                'weight': 'important',
                'company_id': self.company.id,
            },
            {
                'skill_id': foreign.id,
                'department_id': other.id,
                'use_kind': 'home',
                'weight': 'critical',
                'company_id': self.company.id,
            },
        ])
        employee._skill_path_set_skill(own, self._level(skill_type, 'Mid'))
        employee._skill_path_set_skill(wide, self._level(skill_type, 'High'))
        employee._skill_path_set_skill(foreign, self._level(skill_type, 'High'))
        self.assertEqual(employee.skill_path_profile_score, 70)
        self.assertEqual(employee.skill_path_band_id.name, 'Solid')

    def test_foreign_skill_stays_out_of_the_group_and_in_the_other_list(self):
        skill_type = self._skill_type('Foreign', [('Forty', 40), ('High', 100)], ['Local', 'Borrowed'])
        home = self.env['hr.department'].create({'name': 'Foreign Home'})
        other = self.env['hr.department'].create({'name': 'Foreign Other'})
        employee = self._employee('Foreign Person', home)
        local = self._skill(skill_type, 'Local')
        borrowed = self._skill(skill_type, 'Borrowed')
        high = self._level(skill_type, 'High')
        self.env['skill.department.use'].create({
            'skill_id': borrowed.id,
            'department_id': other.id,
            'use_kind': 'home',
            'weight': 'critical',
            'min_level_id': high.id,
            'company_id': self.company.id,
        })
        employee._skill_path_set_skill(local, self._level(skill_type, 'Forty'))
        employee._skill_path_set_skill(borrowed, high)
        self.assertEqual(employee.skill_path_profile_score, 40)
        self.assertEqual(employee.skill_path_band_id.name, 'Developing')
        listed = {
            row['name']: row['coverage']
            for row in self.env['skill.department.use']._skill_path_other_departments(employee)
        }
        self.assertEqual(listed.get('Foreign Other'), 100)

    def test_child_department_overrides_the_parent_line(self):
        skill_type = self._skill_type('Override', [('Low', 20), ('High', 100)], ['Inherited', 'Plain'])
        parent = self.env['hr.department'].create({'name': 'Override Parent'})
        child = self.env['hr.department'].create({'name': 'Override Child', 'parent_id': parent.id})
        employee = self._employee('Override Person', child)
        inherited = self._skill(skill_type, 'Inherited')
        plain = self._skill(skill_type, 'Plain')
        self.env['skill.department.use'].create([
            {
                'skill_id': inherited.id,
                'department_id': parent.id,
                'use_kind': 'home',
                'weight': 'critical',
                'company_id': self.company.id,
            },
            {
                'skill_id': inherited.id,
                'department_id': child.id,
                'use_kind': 'also',
                'weight': 'useful',
                'company_id': self.company.id,
            },
        ])
        employee._skill_path_set_skill(inherited, self._level(skill_type, 'Low'))
        employee._skill_path_set_skill(plain, self._level(skill_type, 'High'))
        self.assertEqual(employee.skill_path_profile_score, 60)
        self.assertEqual(employee.skill_path_band_id.name, 'Solid')

    def test_department_coverage_counts_important_skills_only(self):
        skill_type = self._skill_type('Coverage', [('Beginner', 25)], ['Met', 'Missed'])
        department = self.env['hr.department'].create({'name': 'Coverage Dept'})
        employee = self._employee('Coverage Person', department)
        beginner = self._level(skill_type, 'Beginner')
        met = self._skill(skill_type, 'Met')
        missed = self._skill(skill_type, 'Missed')
        self.env['skill.department.use'].create([
            {
                'skill_id': met.id,
                'department_id': department.id,
                'use_kind': 'home',
                'weight': 'critical',
                'min_level_id': beginner.id,
                'company_id': self.company.id,
            },
            {
                'skill_id': missed.id,
                'department_id': department.id,
                'use_kind': 'also',
                'weight': 'important',
                'min_level_id': beginner.id,
                'company_id': self.company.id,
            },
        ])
        employee._skill_path_set_skill(met, beginner)
        self.assertEqual(employee.skill_path_coverage, 50)

    def test_bar_overflows_on_the_fourth_quarter(self):
        employee = self._employee('Bar Person')
        self.assertEqual((employee.skill_path_level, employee.skill_path_segment), (1, 0))
        employee.skill_path_manual(employee.id, 'First proof')
        self.assertEqual((employee.skill_path_level, employee.skill_path_segment), (1, 1))
        for index in range(3):
            employee.skill_path_manual(employee.id, 'Proof %s' % (index + 2))
        self.assertEqual((employee.skill_path_level, employee.skill_path_segment), (2, 0))

    def test_job_change_fills_one_quarter(self):
        employee = self._employee('Job Person')
        job = self.env['hr.job'].create({'name': 'Fitter'})
        employee.job_id = job
        self.assertEqual((employee.skill_path_level, employee.skill_path_segment), (1, 1))

    def test_branch_history_and_one_segment_per_level(self):
        skill_type = self._skill_type('Tree', [('Beginner', 25), ('Advanced', 75)], ['Safety', 'Welding'])
        department = self.env['hr.department'].create({'name': 'Tree Dept'})
        person = self._user('skill.path.person')
        manager_user = self._user('skill.path.manager')
        manager = self._employee('Tree Manager', department, user=manager_user)
        employee = self._employee('Tree Person', department, parent=manager, user=person)
        beginner = self._level(skill_type, 'Beginner')
        advanced = self._level(skill_type, 'Advanced')
        safety = self._skill(skill_type, 'Safety')
        welding = self._skill(skill_type, 'Welding')
        root = self.env['skill.category'].create({
            'name': 'Site',
            'department_id': department.id,
            'company_id': self.company.id,
        })
        child = self.env['skill.category'].create({
            'name': 'Joining',
            'parent_id': root.id,
            'department_id': department.id,
            'gate_skill_id': safety.id,
            'gate_level_id': beginner.id,
            'company_id': self.company.id,
        })
        safety.category_id = root
        welding.category_id = child
        self.env['skill.prerequisite'].create({
            'skill_id': welding.id,
            'required_skill_id': safety.id,
            'min_level_id': advanced.id,
        })
        tree = employee.skill_path_tree(employee.id)
        joining = self._category_named(tree, 'Joining')
        self.assertFalse(joining['open'])
        self.env['hr.employee'].with_user(person).skill_path_request(safety.id, beginner.id, 'Held the briefing')
        employee.invalidate_recordset()
        self.assertFalse(employee.employee_skill_ids)
        tree = employee.skill_path_tree(employee.id)
        joining = self._category_named(tree, 'Joining')
        self.assertFalse(joining['open'])
        safety_node = self._skill_named(self._category_named(tree, 'Site'), 'Safety')
        self.assertTrue(safety_node['requested'])
        rating = self.env['skill.rating'].search([
            ('employee_id', '=', employee.id),
            ('skill_id', '=', safety.id),
        ])
        with self.assertRaises(UserError):
            rating.with_user(person).action_confirm()
        self.assertFalse(employee.employee_skill_ids)
        rating.with_user(manager_user).action_confirm()
        employee.invalidate_recordset()
        self.assertEqual(employee.skill_path_segment, 1)
        tree = employee.skill_path_tree(employee.id)
        joining = self._category_named(tree, 'Joining')
        self.assertTrue(joining['open'])
        welding_node = self._skill_named(joining, 'Welding')
        self.assertTrue(welding_node['locked'])
        safety_node = self._skill_named(self._category_named(tree, 'Site'), 'Safety')
        self.assertTrue(safety_node['acquired_on'])
        employee._skill_path_set_skill(safety, beginner)
        self.assertEqual(employee.skill_path_segment, 1)
        employee._skill_path_set_skill(safety, advanced)
        self.assertEqual(employee.skill_path_segment, 2)
        tree = employee.skill_path_tree(employee.id)
        safety_node = self._skill_named(self._category_named(tree, 'Site'), 'Safety')
        self.assertEqual(len(safety_node['extensions']), 1)
        self.assertEqual(safety_node['extensions'][0]['level'], 'Advanced')
        joining = self._category_named(tree, 'Joining')
        self.assertFalse(self._skill_named(joining, 'Welding')['locked'])
        employee._skill_path_set_skill(safety, beginner)
        self.assertEqual(employee.skill_path_segment, 2)
        history = self.env['skill.level.history'].search([
            ('employee_id', '=', employee.id),
            ('skill_id', '=', safety.id),
        ])
        self.assertEqual(history[-1].source, 'correction')
        self.assertTrue(self._category_named(employee.skill_path_tree(employee.id), 'Joining')['open'])

    def test_prerequisite_cycle_is_refused(self):
        skill_type = self._skill_type('Cycle', [('Beginner', 25)], ['Alpha', 'Beta'])
        beginner = self._level(skill_type, 'Beginner')
        alpha = self._skill(skill_type, 'Alpha')
        beta = self._skill(skill_type, 'Beta')
        self.env['skill.prerequisite'].create({
            'skill_id': alpha.id,
            'required_skill_id': beta.id,
            'min_level_id': beginner.id,
        })
        with self.assertRaises(ValidationError):
            self.env['skill.prerequisite'].create({
                'skill_id': beta.id,
                'required_skill_id': alpha.id,
                'min_level_id': beginner.id,
            })

    def test_alert_once_per_line_and_to_the_other_manager(self):
        skill_type = self._skill_type('Alert', [('Beginner', 25), ('Advanced', 75)], ['Watch'])
        home = self.env['hr.department'].create({'name': 'Alert Home'})
        other_user = self._user('skill.path.other.manager')
        other_manager = self._employee('Alert Other Manager', user=other_user)
        other = self.env['hr.department'].create({
            'name': 'Alert Other',
            'manager_id': other_manager.id,
        })
        employee = self._employee('Alert Person', home)
        skill = self._skill(skill_type, 'Watch')
        advanced = self._level(skill_type, 'Advanced')
        self.env['skill.department.use'].create({
            'skill_id': skill.id,
            'department_id': other.id,
            'use_kind': 'home',
            'weight': 'critical',
            'min_level_id': advanced.id,
            'notify': True,
            'company_id': self.company.id,
        })
        employee._skill_path_set_skill(skill, advanced)
        def notes():
            return self.env['mail.activity'].search([
                ('res_model', '=', 'hr.employee'),
                ('res_id', '=', employee.id),
            ])
        first = notes()
        self.assertTrue(first.filtered(lambda activity: activity.user_id == other_user))
        bodies = ' '.join(employee.message_ids.mapped('body'))
        self.assertIn('Alert Home', bodies)
        self.assertIn('Alert Other', bodies)
        employee._skill_path_set_skill(skill, advanced)
        self.assertEqual(len(notes()), len(first))
        employee._skill_path_set_skill(skill, self._level(skill_type, 'Beginner'))
        employee._skill_path_set_skill(skill, advanced)
        self.assertGreater(len(notes()), len(first))

    def test_recognition_is_granted_once_and_value_stays_a_proposal(self):
        skill_type = self._skill_type('Reward', [('Beginner', 25), ('Advanced', 75)], ['Craft'])
        employee = self._employee('Reward Person')
        skill = self._skill(skill_type, 'Craft')
        thanks = self.env['skill.reward'].create({
            'name': 'Thanks',
            'kind': 'recognition',
            'notice': 'Well shown.',
            'company_id': self.company.id,
        })
        day = self.env['skill.reward'].create({
            'name': 'Extra day',
            'kind': 'valued',
            'notice': 'A day off.',
            'company_id': self.company.id,
        })
        self.env['skill.reward.rule'].create([
            {'reward_id': thanks.id, 'event': 'first_entry'},
            {'reward_id': thanks.id, 'event': 'first_entry'},
            {'reward_id': day.id, 'event': 'level_up'},
        ])
        employee._skill_path_set_skill(skill, self._level(skill_type, 'Beginner'))
        grants = self.env['skill.reward.grant'].search([
            ('employee_id', '=', employee.id),
            ('reward_id', '=', thanks.id),
        ])
        self.assertEqual(len(grants), 1)
        self.assertEqual(grants.state, 'granted')
        self.assertTrue(grants.notified_on)
        log = grants.milestone_log_id
        self.env['skill.reward.rule']._skill_path_apply(employee, log)
        grants = self.env['skill.reward.grant'].search([
            ('employee_id', '=', employee.id),
            ('reward_id', '=', thanks.id),
        ])
        self.assertEqual(len(grants), 1)
        employee._skill_path_set_skill(skill, self._level(skill_type, 'Advanced'))
        proposal = self.env['skill.reward.grant'].search([
            ('employee_id', '=', employee.id),
            ('reward_id', '=', day.id),
        ])
        self.assertEqual(proposal.state, 'proposed')
        self.assertFalse(proposal.notified_on)
        proposal.action_grant()
        self.assertEqual(proposal.state, 'granted')
        self.assertTrue(proposal.notified_on)

    def test_person_cannot_write_their_own_skill(self):
        skill_type = self._skill_type('Own', [('Beginner', 25)], ['Private'])
        person = self._user('skill.path.private')
        employee = self._employee('Private Person', user=person)
        skill = self._skill(skill_type, 'Private')
        with self.assertRaises(UserError):
            self.env['hr.employee.skill'].with_user(person).create({
                'employee_id': employee.id,
                'skill_id': skill.id,
                'skill_type_id': skill_type.id,
                'skill_level_id': self._level(skill_type, 'Beginner').id,
            })
