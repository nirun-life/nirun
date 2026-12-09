#  Copyright (c) 2023 NSTDA

from odoo import api, models

from .buddhist_era import buddhist_era


class DateConverter(models.AbstractModel):
    _inherit = "ir.qweb.field.date"

    @api.model
    def value_to_html(self, value, options):
        with buddhist_era():
            return super().value_to_html(value, options)


class DateTimeConverter(models.AbstractModel):
    _inherit = "ir.qweb.field.datetime"

    @api.model
    def value_to_html(self, value, options):
        with buddhist_era():
            return super().value_to_html(value, options)
