from odoo import fields, models


class Partner(models.Model):
    _inherit = "res.partner"

    line = fields.Char("LINE ID")

    _line_uniq = models.Constraint(
        "UNIQUE(line)",
        "LINE ID must be unique",
    )
