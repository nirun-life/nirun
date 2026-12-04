#  Copyright (c) 2023 NSTDA

from odoo import api, fields, models


class ProcedureCode(models.Model):
    _inherit = "ni.procedure.code"
    _rec_names_search = ["name", "code", "code_simplify", "abbr"]

    code_simplify = fields.Char(
        compute="_compute_code_simplify", store=True, index=True
    )
    chapter_id = fields.Many2one("ni.procedure.chapter")

    _sql_constraints = [
        (
            "system_code_uniq",
            "unique (system_id, code, name)",
            "This code-name already exists!",
        ),
    ]

    @api.depends("code")
    def _compute_code_simplify(self):
        for rec in self:
            if rec.code:
                rec.code_simplify = rec.code.replace(".", "")
