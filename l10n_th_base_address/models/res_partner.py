#  Copyright (c) 2026 NSTDA

from odoo import api, models


class Partner(models.Model):
    _inherit = "res.partner"

    @api.model
    def _th_address_from_city(self, city):
        """Address values of a Thai city row named "ต.X, อ.Y" (or "แขวงX, เขตY"):
        the sub-district goes to street2 and the district to city."""
        vals = {
            "city_id": city.id,
            "zip": city.zipcode,
            "state_id": city.state_id.id,
            "country_id": city.country_id.id,
        }
        sub_district, sep, district = (city.name or "").partition(", ")
        if sep:
            vals.update(street2=sub_district, city=district)
        else:
            vals["city"] = city.name
        return vals

    @api.onchange("city_id")
    def _onchange_city_id(self):
        res = super()._onchange_city_id()
        for rec in self.filtered(lambda p: p.city_id.country_id.code == "TH"):
            rec.update(self._th_address_from_city(rec.city_id))
        return res
