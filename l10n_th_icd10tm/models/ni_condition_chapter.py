#  Copyright (c) 2021-2023 NSTDA

from odoo import api, fields, models


class ConditionChapter(models.Model):
    _name = "ni.condition.chapter"
    _description = "Chapter"
    _inherit = "ni.coding"

    chapter = fields.Char()
    block_ids = fields.One2many("ni.condition.block", "chapter_id")

    @api.depends("chapter", "name", "code")
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = self.env._(
                "Chapter %(chapter)s %(name)s (%(code)s)",
                chapter=rec.chapter,
                name=rec.name,
                code=rec.code,
            )
