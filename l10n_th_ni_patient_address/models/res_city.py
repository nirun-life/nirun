#  Copyright (c) 2024 NSTDA
from odoo import api, fields, models
from odoo.osv import expression


class City(models.Model):
    _inherit = "res.city"

    th_search_name = fields.Char(
        compute="_compute_th_search_name", store=True, index="trigram"
    )

    @api.depends("name", "state_id", "zipcode", "zip_area")
    def _compute_th_search_name(self):
        for rec in self:
            parts = [rec.name, rec.state_id.name, rec.zipcode, rec.zip_area]
            rec.th_search_name = " ".join(p for p in parts if p)

    @api.depends("name", "state_id", "zipcode", "zip_area", "country_id")
    def _compute_display_name(self):
        """A Thai row reads "ต.X, อ.Y, province, zip (area)"."""
        thai = self.filtered(lambda c: c.country_id.code == "TH")
        for rec in thai:
            parts = [rec.name, rec.state_id.name, rec.zipcode]
            name = ", ".join(p for p in parts if p)
            rec.display_name = f"{name} ({rec.zip_area})" if rec.zip_area else name
        return super(City, self - thai)._compute_display_name()

    @api.model
    def _search_display_name(self, operator, value):
        """Every word must match; "/1234" searches a district code and "/123456" a
        sub-district code."""
        if value and operator == "ilike":
            code = value[1:] if value.startswith("/") else ""
            if code.isdigit() and len(code) in (4, 6):
                field = "district_code" if len(code) == 4 else "sub_district_code"
                return [(field, "=", code)]
            words = [[("th_search_name", "ilike", w)] for w in value.split()]
            if words:
                return expression.AND(words)
        return super()._search_display_name(operator, value)
