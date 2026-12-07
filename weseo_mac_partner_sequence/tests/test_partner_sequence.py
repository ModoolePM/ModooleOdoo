# -*- coding: utf-8 -*-
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPartnerSequence(TransactionCase):

    def test_customer_number_advances_on_save_only(self):
        partner = self.env['res.partner'].create({
            'name': 'MAC Test Customer',
            'weseo_partner_role': 'customer',
        })
        self.assertEqual(partner.ref, '208000')
        second = self.env['res.partner'].create({
            'name': 'MAC Test Customer 2',
            'weseo_partner_role': 'customer',
            'ref': '208000',
        })
        self.assertEqual(second.ref, '208001')

    def test_child_contact_gets_no_number(self):
        company = self.env['res.partner'].create({
            'name': 'MAC Test Company',
            'is_company': True,
            'weseo_partner_role': 'customer',
        })
        child = self.env['res.partner'].create({
            'name': 'MAC Test Person',
            'parent_id': company.id,
            'weseo_partner_role': 'customer',
        })
        self.assertFalse(child.ref)
        self.assertFalse(child.weseo_supplier_number)

    def test_both_adds_only_the_missing_number(self):
        partner = self.env['res.partner'].create({
            'name': 'MAC Test Both',
            'weseo_partner_role': 'customer',
        })
        customer_number = partner.ref
        partner.weseo_partner_role = 'both'
        self.assertEqual(partner.ref, customer_number)
        self.assertEqual(partner.weseo_supplier_number, '300001')

    def test_assigned_number_cannot_be_cleared(self):
        partner = self.env['res.partner'].create({
            'name': 'MAC Test Keep',
            'weseo_partner_role': 'supplier',
        })
        with self.assertRaises(UserError):
            partner.weseo_supplier_number = False

    def test_duplicate_number_is_refused(self):
        self.env['res.partner'].create({
            'name': 'MAC Test First',
            'weseo_partner_role': 'customer',
            'ref': '300500',
        })
        with self.assertRaises(ValidationError):
            self.env['res.partner'].create({
                'name': 'MAC Test Clash',
                'weseo_partner_role': 'supplier',
                'weseo_supplier_number': '300500',
            })
