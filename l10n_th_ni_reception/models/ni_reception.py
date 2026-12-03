#  Copyright (c) 2021-2023. NSTDA

from odoo import api, fields, models


class Reception(models.Model):
    _inherit = "ni.reception"

    city_id = fields.Many2one("res.city", "Address", index=True)
    # a Thai city fills sub-district, district, postcode and province
    street2 = fields.Char(compute="_compute_th_address", readonly=False, store=True)
    city = fields.Char(compute="_compute_th_address", readonly=False, store=True)
    zip = fields.Char(compute="_compute_th_address", readonly=False, store=True)
    state_id = fields.Many2one(
        compute="_compute_th_address", readonly=False, store=True
    )

    coverage_type_id = fields.Many2one(
        "ni.coverage.type",
        "Coverage in Use",
        domain="['|', ('child_count', '=', 0), ('parent_id', '!=', False)]",
        compute="_compute_coverage_type_ids",
        readonly=False,
        store=True,
    )
    coverage_type_parent_id = fields.Many2one(
        related="coverage_type_id.parent_id", string="Coverage Group"
    )

    @api.depends("city_id")
    def _compute_th_address(self):
        Partner = self.env["res.partner"]
        for rec in self:
            if rec.city_id:
                vals = Partner._th_address_from_city(rec.city_id)
                rec.update({k: vals[k] for k in ("street2", "city", "zip", "state_id")})
            else:
                rec.update(
                    {
                        "street2": rec.street2,
                        "city": rec.city,
                        "zip": rec.zip,
                        "state_id": rec.state_id,
                    }
                )

    @api.depends("coverage_type_ids")
    def _compute_coverage_type_ids(self):
        for rec in self:
            if not rec.coverage_type_ids:
                rec.coverage_type_id = False
            elif rec.coverage_type_id not in rec.coverage_type_ids:
                rec.coverage_type_id = rec.coverage_type_ids[0]

    def action_submit(self):
        # the form shows only the coverage in use: keep it on the patient too
        for rec in self.filtered("coverage_type_id"):
            if rec.coverage_type_id not in rec.coverage_type_ids:
                rec.coverage_type_ids |= rec.coverage_type_id
        return super().action_submit()

    def _get_patient_field(self):
        return super()._get_patient_field() + ["city_id"]

    def _get_encounter_field(self):
        return super()._get_encounter_field() + ["coverage_type_id"]
