#  Copyright (c) 2023 NSTDA

from odoo import models
from odoo.tools import get_lang

from .buddhist_era import is_buddhist_lang, to_buddhist_years


class Base(models.AbstractModel):
    _inherit = "base"

    def _read_group_format_result(self, rows_dict, lazy_groupby):
        """B.E. years in the labels of date and datetime groups."""
        super()._read_group_format_result(rows_dict, lazy_groupby)
        if not is_buddhist_lang(get_lang(self.env).code):
            return
        for group in lazy_groupby:
            field = self._fields[group.split(":")[0].split(".")[0]]
            if field.type not in ("date", "datetime"):
                continue
            for row in rows_dict:
                # __range is set for a date group with a value only
                if (row.get("__range") or {}).get(group):
                    row[group] = to_buddhist_years(row[group])
