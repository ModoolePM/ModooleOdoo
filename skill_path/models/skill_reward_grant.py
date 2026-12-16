# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError

GRANT_STATES = [
    ('proposed', 'Proposal'),
    ('granted', 'Granted'),
]


class SkillRewardGrant(models.Model):
    """A reward offered to one person. Recognition is granted at once. A reward with value waits for HR."""

    _name = 'skill.reward.grant'
    _description = 'Skill Reward Grant'
    _order = 'id desc'

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Employee',
        required=True,
        ondelete='cascade',
        index=True,
    )
    reward_id = fields.Many2one(
        comodel_name='skill.reward',
        string='Reward',
        required=True,
        ondelete='restrict',
    )
    state = fields.Selection(
        selection=GRANT_STATES,
        string='Status',
        required=True,
        default='proposed',
    )
    milestone_log_id = fields.Many2one(
        comodel_name='skill.milestone.log',
        string='Proof',
        ondelete='set null',
        index='btree_not_null',
        copy=False,
    )
    notified_on = fields.Datetime(string='Told the Person On', copy=False)
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        grants = super().create(vals_list)
        grants.filtered(lambda grant: grant.state == 'granted')._skill_path_notify_person()
        grants.filtered(lambda grant: grant.state == 'proposed')._skill_path_notify_hr()
        return grants

    def write(self, vals):
        res = super().write(vals)
        if vals.get('state') == 'granted':
            self._skill_path_notify_person()
        return res

    def action_grant(self):
        """HR gives a reward that has a value. The person hears about it only now."""
        if not self.env.user.has_group('hr.group_hr_user'):
            raise UserError(self.env._('Only HR can grant a reward that has a value.'))
        self.write({'state': 'granted'})

    def _skill_path_notify_person(self):
        """Activity and a message to the person. A second call does not send it again."""
        for grant in self:
            if grant.notified_on or grant.state != 'granted':
                continue
            employee = grant.employee_id
            body = grant.reward_id.notice or grant.reward_id.name
            partners = employee.user_id.partner_id
            employee.message_post(
                body=body,
                partner_ids=partners.ids,
                subtype_xmlid='mail.mt_comment',
            )
            if employee.user_id:
                employee.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary=self.env._('Reward: %(name)s', name=grant.reward_id.name),
                    note=body,
                    user_id=employee.user_id.id,
                )
            grant.notified_on = fields.Datetime.now()

    def _skill_path_notify_hr(self):
        """A reward with a value is only a proposal until someone in HR grants it."""
        hr_users = self.env.ref('hr.group_hr_user').user_ids
        for grant in self:
            employee = grant.employee_id
            users = hr_users.filtered(
                lambda hr_user: not hr_user.share and employee.company_id in hr_user.company_ids
            )
            note = self.env._(
                '%(employee)s may receive %(reward)s. It stays a proposal until HR grants it.',
                employee=employee.name,
                reward=grant.reward_id.name,
            )
            for hr_user in users:
                employee.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary=self.env._('Reward proposal'),
                    note=note,
                    user_id=hr_user.id,
                )
