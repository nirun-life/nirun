from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    motto = fields.Text(help="Employee's Motto...")


class HrEmployeePublic(models.Model):
    _inherit = "hr.employee.public"

    motto = fields.Text(readonly=True, help="Employee's Motto...")
