# -*- coding: utf-8 -*-
from odoo import api, models
from odoo.exceptions import UserError


class HrEmployeeSkill(models.Model):
    """Turn a real skill change into history, a proof and, when it is due, an alert."""

    _inherit = 'hr.employee.skill'

    def _skill_path_blocked(self, employee):
        """The person cannot write their own level. The request is the only way in.

        hr.employee is readable by HR only, so the link to the user is checked as superuser.
        That read decides a refusal. It does not open the employee.
        """
        if self.env.su or self.env.context.get('skill_path_allow'):
            return False
        user = self.env.user
        if user.has_group('hr.group_hr_user'):
            return False
        employee = employee.sudo()
        if employee.parent_id.user_id == user:
            return False
        return employee.user_id == user

    def _skill_path_refuse_self_edit(self, employees):
        for employee in employees:
            if employee and self._skill_path_blocked(employee):
                raise UserError(self.env._(
                    'Request the level from your manager. You cannot set your own skill.'
                ))

    @api.model_create_multi
    def create(self, vals_list):
        employees = self.env['hr.employee'].browse([
            vals.get('employee_id') for vals in vals_list if vals.get('employee_id')
        ])
        self._skill_path_refuse_self_edit(employees)
        records = super().create(vals_list)
        for record in records:
            record.employee_id._skill_path_register_level(record)
        return records

    def write(self, vals):
        if 'skill_level_id' in vals or 'skill_id' in vals:
            self._skill_path_refuse_self_edit(self.employee_id)
        return super().write(vals)
