#  Copyright (c) 2021-2023. NSTDA

from odoo import api, fields, models


ADDRESS_FIELDS = ("street2", "city", "zip", "state_id")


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
    # its own compute: a value given for a field (the country has a default)
    # would stop the compute of every field it fills
    country_id = fields.Many2one(
        compute="_compute_th_country", readonly=False, store=True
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
                rec.update({k: vals[k] for k in ADDRESS_FIELDS})
            else:
                # no city: the address typed in stays
                rec.update({k: rec[k] for k in ADDRESS_FIELDS})

    @api.depends("city_id")
    def _compute_th_country(self):
        for rec in self:
            rec.country_id = rec.city_id.country_id or rec.country_id

    @api.model_create_multi
    def create(self, vals_list):
        # the country has a default (the company's), which would win over the
        # computed one: take the city's country
        for vals in vals_list:
            if vals.get("city_id"):
                city = self.env["res.city"].browse(vals["city_id"])
                vals["country_id"] = city.country_id.id
        return super().create(vals_list)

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
        res = super().action_submit()
        # a new patient gets the coverages from patient_data(); an existing one
        # keeps its coverages and gets the ones picked here
        for rec in self:
            patient = rec.patient_id.sudo()
            missing = rec.coverage_type_ids - patient.coverage_type_ids
            if missing:
                patient.write(
                    {"coverage_type_ids": [fields.Command.link(c.id) for c in missing]}
                )
        return res

    def _get_patient_field(self):
        return super()._get_patient_field() + ["city_id"]

    def _get_encounter_field(self):
        return super()._get_encounter_field() + ["coverage_type_id"]
