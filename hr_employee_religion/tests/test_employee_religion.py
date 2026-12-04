#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestEmployeeReligion(TransactionCase):
    def test_religion_on_employee_and_public_employee(self):
        religion = self.env["res.religion"].search([], limit=1)
        self.assertTrue(religion)
        employee = self.env["hr.employee"].create(
            {"name": "Religion Employee", "religion_id": religion.id}
        )
        public = self.env["hr.employee.public"].browse(employee.id)
        self.assertEqual(public.religion_id, religion)
