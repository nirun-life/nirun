#  Copyright (c) 2026 NSTDA
from odoo import api, fields, models


class PatientSmartcard(models.Model):
    _inherit = "ni.patient.smartcard"

    # not copied: update_to() writes the patient address itself
    city_id = fields.Many2one("res.city", copy=False)
    state_id = fields.Many2one("res.country.state", copy=False)
    country_id = fields.Many2one("res.country", copy=False)

    @api.model
    def _th_card_cities(self, card_data):
        """The city rows of the card's sub-district and district. The card has
        "ตำบลX#อำเภอY" (or "แขวงX#เขตY" in Bangkok); the rows are named
        "ต.X, อ.Y" (or "แขวงX, เขตY"), one per postcode."""
        datas = (card_data or "").split("#")
        parts = [datas[i] for i in range(14, 16) if i < len(datas) and datas[i]]
        if not parts:
            return self.env["res.city"]
        city_name = ", ".join(parts).replace("ตำบล", "ต.").replace("อำเภอ", "อ.")
        return self.env["res.city"].search(
            [("name", "=", city_name), ("country_id.code", "=", "TH")]
        )

    def parse_card_data(self, card_data):
        val = super().parse_card_data(card_data)
        cities = self._th_card_cities(card_data)
        if cities:
            # the card has no postcode: a sub-district with several postcodes
            # gets no city, only its province and country
            states = cities.state_id
            val.update(
                {
                    "city_id": cities.id if len(cities) == 1 else False,
                    "state_id": states.id if len(states) == 1 else False,
                    "country_id": cities.country_id[:1].id,
                }
            )
        return val

    def update_to(self, patient=None):
        res = super().update_to(patient)
        Partner = self.env["res.partner"]
        for rec in self:
            cities = rec.city_id or rec._th_card_cities(rec.card_data)
            patient = rec.patient_id
            if not cities or not patient:
                continue
            if len(cities) == 1:
                vals = Partner._th_address_from_city(cities)
            elif patient.city_id in cities:
                # the patient's row is one of the card's: keep its postcode
                continue
            else:
                # the postcode is left for the user to pick
                vals = Partner._th_address_from_city(cities[0])
                vals.update(city_id=False, zip=False)
                if len(cities.state_id) > 1:
                    vals["state_id"] = False
            patient.update(vals)
        return res
