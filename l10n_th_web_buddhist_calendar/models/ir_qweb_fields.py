#  Copyright (c) 2023 NSTDA

from odoo import api, models

from .buddhist_era import is_buddhist_lang, to_buddhist_years


class DateConverter(models.AbstractModel):
    _inherit = "ir.qweb.field.date"

    @api.model
    def value_to_html(self, value, options):
        result = super().value_to_html(value, options)
        if is_buddhist_lang(self.user_lang().code):
            result = to_buddhist_years(result)
        return result


class DateTimeConverter(models.AbstractModel):
    _inherit = "ir.qweb.field.datetime"

    @api.model
    def value_to_html(self, value, options):
        result = super().value_to_html(value, options)
        if is_buddhist_lang(self.user_lang().code):
            result = to_buddhist_years(result)
        return result
