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
    def _name_search(self, name, domain=None, operator="ilike", limit=None, order=None):
        """Every word must match; "/1234" searches a district code and "/123456" a
        sub-district code."""
        if name and operator == "ilike":
            code = name[1:] if name.startswith("/") else ""
            if code.isdigit() and len(code) in (4, 6):
                field = "district_code" if len(code) == 4 else "sub_district_code"
                domain = expression.AND([domain or [], [(field, "=", code)]])
                return self._search(domain, limit=limit, order=order)
            words = [("th_search_name", "ilike", w) for w in name.split()]
            if words:
                domain = expression.AND([domain or []] + [[w] for w in words])
                return self._search(domain, limit=limit, order=order)
        return super()._name_search(
            name, domain=domain, operator=operator, limit=limit, order=order
        )
