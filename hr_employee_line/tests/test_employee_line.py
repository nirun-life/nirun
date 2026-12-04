#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestEmployeeLine(TransactionCase):
    def test_line_on_employee_and_public_employee(self):
        employee = self.env["hr.employee"].create(
            {"name": "Line Employee", "line": "employee-line"}
        )
        self.assertEqual(employee.line, "employee-line")
        public = self.env["hr.employee.public"].browse(employee.id)
        self.assertEqual(public.line, "employee-line")
