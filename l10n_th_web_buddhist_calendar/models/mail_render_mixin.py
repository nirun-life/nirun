#  Copyright (c) 2023 NSTDA

from odoo import api, models
from odoo.tools import get_lang

from .buddhist_era import is_buddhist_lang, to_buddhist_years


class MailRenderMixin(models.AbstractModel):
    _inherit = "mail.render.mixin"

    @api.model
    def _render_eval_context(self):
        """B.E. years from ``format_date`` and ``format_datetime`` in templates."""
        render_context = super()._render_eval_context()
        core_format_date = render_context["format_date"]
        core_format_datetime = render_context["format_datetime"]

        def to_display_years(text, lang_code):
            if is_buddhist_lang(get_lang(self.env, lang_code).code):
                return to_buddhist_years(text)
            return text

        def format_date(date, date_format=False, lang_code=False):
            text = core_format_date(date, date_format, lang_code)
            return to_display_years(text, lang_code)

        def format_datetime(dt, tz=False, dt_format=False, lang_code=False):
            text = core_format_datetime(dt, tz, dt_format, lang_code)
            return to_display_years(text, lang_code)

        render_context["format_date"] = format_date
        render_context["format_datetime"] = format_datetime
        return render_context
