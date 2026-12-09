#  Copyright (c) 2023 NSTDA

from odoo import models
from odoo.tools import get_lang

from .buddhist_era import buddhist_era, is_buddhist_lang, to_buddhist_week_label


class Base(models.AbstractModel):
    _inherit = "base"

    def _read_group_format_result(self, rows_dict, lazy_groupby):
        """B.E. years in the labels of date and datetime groups."""
        with buddhist_era():
            super()._read_group_format_result(rows_dict, lazy_groupby)
        if not is_buddhist_lang(get_lang(self.env).code):
            return
        for group in lazy_groupby:
            if group.partition(":")[2] != "week":
                continue
            for row in rows_dict:
                # __range is set for a date group with a value only
                if (row.get("__range") or {}).get(group):
                    row[group] = to_buddhist_week_label(row[group])
