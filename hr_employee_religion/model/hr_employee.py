from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    religion_id = fields.Many2one("res.religion")


class HrEmployeePublic(models.Model):
    _inherit = "hr.employee.public"

    religion_id = fields.Many2one("res.religion", readonly=True)
