# -*- coding: utf-8 -*-
from odoo import fields, models


class SkillAlert(models.Model):
    """Remembers that a department line was already crossed, so a plain save does not notify again."""

    _name = 'skill.alert'
    _description = 'Skill Alert'
    _order = 'id desc'

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Employee',
        required=True,
        ondelete='cascade',
        index=True,
    )
    department_use_id = fields.Many2one(
        comodel_name='skill.department.use',
        string='Department Line',
        required=True,
        ondelete='cascade',
        index=True,
    )
    above = fields.Boolean(
        string='Currently Above',
        help='Cleared when the person drops below the line, so the next crossing notifies again.',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        related='employee_id.company_id',
        store=True,
        index=True,
    )

    _skill_path_alert_once = models.Constraint(
        'UNIQUE(employee_id, department_use_id)',
        'This department line already has an alert for this person.',
    )

    def _skill_path_sync(self, employee, skill):
        """Notify the first time a flagged line is crossed, including the manager of another department."""
        uses = self.env['skill.department.use'].search([
            ('skill_id', '=', skill.id),
            ('company_id', '=', employee.company_id.id),
            ('state', '=', 'active'),
            ('notify', '=', True),
        ])
        held = employee._skill_path_current_by_skill().get(skill.id)
        progress = held.level_progress if held else -1
        for use in uses:
            above = progress >= use._skill_path_minimum_progress()
            alert = self.search([
                ('employee_id', '=', employee.id),
                ('department_use_id', '=', use.id),
            ], limit=1)
            if above and (not alert or not alert.above):
                if not alert:
                    alert = self.create({
                        'employee_id': employee.id,
                        'department_use_id': use.id,
                        'above': True,
                    })
                else:
                    alert.above = True
                employee._skill_path_notify_alert(use)
            elif alert and not above and alert.above:
                alert.above = False
