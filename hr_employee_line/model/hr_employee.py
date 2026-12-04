from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    line = fields.Char("LINE ID")


class HrEmployeePublic(models.Model):
    _inherit = "hr.employee.public"

    line = fields.Char("LINE ID", readonly=True)
