#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestEmployeeMotto(TransactionCase):
    def test_motto_on_employee_and_public_employee(self):
        employee = self.env["hr.employee"].create(
            {"name": "Motto Employee", "motto": "Care for everyone"}
        )
        public = self.env["hr.employee.public"].browse(employee.id)
        self.assertEqual(public.motto, "Care for everyone")
