#  Copyright (c) 2026 NSTDA
from odoo import api, models


class Patient(models.Model):
    _inherit = "ni.patient"

    @api.onchange("city_id")
    def _onchange_th_city_id(self):
        for rec in self.filtered("city_id"):
            rec.update(self.env["res.partner"]._th_address_from_city(rec.city_id))
