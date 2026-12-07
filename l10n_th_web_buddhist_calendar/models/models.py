#  Copyright (c) 2023 NSTDA

from odoo import models
from odoo.tools import get_lang

from .buddhist_era import is_buddhist_lang, to_buddhist_years


class Base(models.AbstractModel):
    _inherit = "base"

    def _web_read_group_groupby_formatter(self, groupby_spec, values):
        """B.E. years in the labels of date and datetime groups."""
        formatter = super()._web_read_group_groupby_formatter(groupby_spec, values)
        field = self._fields.get(groupby_spec.split(":")[0].split(".")[0])
        if (
            not field
            or field.type not in ("date", "datetime")
            or not is_buddhist_lang(get_lang(self.env).code)
        ):
            return formatter

        def formatter_buddhist_era(value):
            group_value, domain = formatter(value)
            # (range start, label) for a date group with a value; numeric
            # granularities (year_number, ...) return a bare number
            if isinstance(group_value, tuple):
                group_value = (group_value[0], to_buddhist_years(group_value[1]))
            return group_value, domain

        return formatter_buddhist_era
