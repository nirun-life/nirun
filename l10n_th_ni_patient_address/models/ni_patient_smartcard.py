#  Copyright (c) 2026 NSTDA
from odoo import fields, models


class PatientSmartcard(models.Model):
    _inherit = "ni.patient.smartcard"

    city_id = fields.Many2one("res.city")
    state_id = fields.Many2one("res.country.state")
    country_id = fields.Many2one("res.country")

    def parse_card_data(self, card_data):
        val = super().parse_card_data(card_data)
        datas = card_data.split("#")
        # the card has "ตำบลX#อำเภอY" (or "แขวงX#เขตY" in Bangkok); the cities are
        # named "ต.X, อ.Y" (or "แขวงX, เขตY")
        parts = [datas[i] for i in range(14, 16) if i < len(datas) and datas[i]]
        city_name = ", ".join(parts).replace("ตำบล", "ต.").replace("อำเภอ", "อ.")
        city = self.env["res.city"].search([("name", "=", city_name)], limit=1)
        if city:
            val.update(
                {
                    "city_id": city.id,
                    "state_id": city.state_id.id,
                    "country_id": city.country_id.id,
                }
            )
        return val

    def update_to(self, patient=None):
        res = super().update_to(patient)
        for rec in self.filtered("city_id"):
            rec.patient_id.update(
                self.env["res.partner"]._th_address_from_city(rec.city_id)
            )
        return res
