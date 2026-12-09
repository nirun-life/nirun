#  Copyright (c) 2023 NSTDA

from odoo import api, models

from .buddhist_era import buddhist_era


class MailRenderMixin(models.AbstractModel):
    _inherit = "mail.render.mixin"

    @api.model
    def _render_eval_context(self):
        """B.E. years from ``format_date`` and ``format_datetime`` in templates."""
        render_context = super()._render_eval_context()
        core_format_date = render_context["format_date"]
        core_format_datetime = render_context["format_datetime"]

        def format_date(date, date_format=False, lang_code=False):
            with buddhist_era():
                return core_format_date(date, date_format, lang_code)

        def format_datetime(dt, tz=False, dt_format=False, lang_code=False):
            with buddhist_era():
                return core_format_datetime(dt, tz, dt_format, lang_code)

        render_context["format_date"] = format_date
        render_context["format_datetime"] = format_datetime
        return render_context
