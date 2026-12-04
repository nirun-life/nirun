#  Copyright (c) 2021-2023 NSTDA

from odoo import api, fields, models


class ConditionCode(models.Model):
    _inherit = "ni.condition.code"
    _rec_names_search = ["name", "code", "code_simplify", "abbr"]

    code_simplify = fields.Char(
        compute="_compute_code_simplify", store=True, index=True
    )
    chapter_id = fields.Many2one(
        "ni.condition.chapter", related="block_id.chapter_id", store=True
    )
    block_id = fields.Many2one("ni.condition.block")
    level = fields.Integer(default=1)
    type = fields.Selection(
        [("code", "Code"), ("header", "Header")], default="code", required=True
    )

    @api.depends("code")
    def _compute_code_simplify(self):
        for rec in self:
            if rec.code:
                rec.code_simplify = rec.code.replace(".", "")
