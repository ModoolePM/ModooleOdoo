# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

RATING_STATES = [
    ('open', 'Open'),
    ('confirmed', 'Confirmed'),
    ('refused', 'Refused'),
]


class SkillRating(models.Model):
    """A request or a direct rating. The skill changes only when someone else confirms it."""

    _name = 'skill.rating'
    _description = 'Skill Rating'
    _inherit = ['mail.thread']
    _order = 'id desc'

    employee_id = fields.Many2one(
        comodel_name='hr.employee',
        string='Employee',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True,
    )
    skill_id = fields.Many2one(
        comodel_name='hr.skill',
        string='Skill',
        required=True,
        ondelete='restrict',
        index=True,
    )
    skill_type_id = fields.Many2one(
        comodel_name='hr.skill.type',
        related='skill_id.skill_type_id',
    )
    requested_level_id = fields.Many2one(
        comodel_name='hr.skill.level',
        string='Requested Level',
        required=True,
        domain="[('skill_type_id', '=', skill_type_id)]",
    )
    confirmed_level_id = fields.Many2one(
        comodel_name='hr.skill.level',
        string='Confirmed Level',
        domain="[('skill_type_id', '=', skill_type_id)]",
    )
    reason = fields.Text(string='What Was Shown', required=True)
    refuse_reason = fields.Text(string='Refusal')
    state = fields.Selection(
        selection=RATING_STATES,
        string='Status',
        required=True,
        default='open',
        tracking=True,
        copy=False,
    )
    requester_id = fields.Many2one(
        comodel_name='res.users',
        string='Requester',
        default=lambda self: self.env.user,
        required=True,
        index=True,
    )
    confirmer_id = fields.Many2one(
        comodel_name='res.users',
        string='Confirmed By',
        copy=False,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        related='employee_id.company_id',
        store=True,
        index=True,
    )

    @api.constrains('employee_id', 'skill_id', 'state', 'requested_level_id')
    def _check_skill_path_rating(self):
        for rating in self:
            if rating.requested_level_id.skill_type_id != rating.skill_id.skill_type_id:
                raise ValidationError(self.env._('The requested level does not belong to this skill.'))
            if rating.state != 'open':
                continue
            other = self.search_count([
                ('id', '!=', rating.id),
                ('employee_id', '=', rating.employee_id.id),
                ('skill_id', '=', rating.skill_id.id),
                ('state', '=', 'open'),
            ])
            if other:
                raise ValidationError(self.env._(
                    'There is already an open request for %(skill)s.',
                    skill=rating.skill_id.display_name,
                ))

    def _skill_path_check_confirmer(self, user):
        """The person cannot confirm themselves. The direct manager can. HR can, except their own."""
        self.ensure_one()
        if self.employee_id.user_id == user:
            raise UserError(self.env._('You cannot confirm your own skill request.'))
        if user.has_group('hr.group_hr_user'):
            return
        if self.employee_id.parent_id.user_id == user:
            return
        raise UserError(self.env._('Only the direct manager or HR can confirm a skill.'))

    def action_confirm(self):
        """Write the confirmed level. The request itself never changed the skill."""
        user = self.env.user
        for rating in self.sudo():
            if rating.state != 'open':
                raise UserError(self.env._('This request is already closed.'))
            rating._skill_path_check_confirmer(user)
            level = rating.confirmed_level_id or rating.requested_level_id
            rating.employee_id._skill_path_check_can_set(rating.skill_id)
            source = 'certificate' if rating.skill_id.skill_type_id.is_certification else 'rating'
            rating.write({
                'state': 'confirmed',
                'confirmed_level_id': level.id,
                'confirmer_id': user.id,
            })
            rating.employee_id.with_context(
                skill_path_allow=True,
                skill_path_source=source,
                skill_path_rating_id=rating.id,
            )._skill_path_set_skill(rating.skill_id, level)
            rating.employee_id.message_post(
                body=self.env._(
                    '%(skill)s is now %(level)s.',
                    skill=rating.skill_id.name,
                    level=level.name,
                ),
                subtype_xmlid='mail.mt_note',
            )

    def action_refuse(self):
        """Keep the current level and tell the person why."""
        user = self.env.user
        for rating in self.sudo():
            if rating.state != 'open':
                raise UserError(self.env._('This request is already closed.'))
            rating._skill_path_check_confirmer(user)
            if not (rating.refuse_reason or '').strip():
                raise UserError(self.env._('A refusal needs a reason.'))
            rating.write({
                'state': 'refused',
                'confirmer_id': user.id,
            })
            employee = rating.employee_id
            body = rating.refuse_reason.strip()
            partners = employee.user_id.partner_id
            employee.message_post(
                body=body,
                partner_ids=partners.ids,
                subtype_xmlid='mail.mt_comment',
            )
