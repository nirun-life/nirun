#  Copyright (c) 2023 NSTDA
import base64
import logging

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.misc import file_open

from odoo.addons.ni_observation.models import ni_observation_vitalsign_mixin as vs

_logger = logging.getLogger(__name__)

PATIENT_FIELD = [
    "company_id",
    "partner_id",
    "title_id",
    "name",
    "image_1920",
    "gender",
    "street",
    "street2",
    "city",
    "state_id",
    "zip",
    "country_id",
    "nationality_id",
    "birthdate",
    "identification_id",
    "email",
    "mobile",
    "phone",
    "blood_abo",
    "blood_rh",
    "condition_ids",
    "allergy_ids",
    "coverage_type_ids",
]

ENCOUNTER_FIELD = [
    "company_id",
    "patient_id",
    "chief_complaint",
    "reason_ids",
    "priority",
    "class_id",
    "identifier",
    "department_id",
    "performer_id",
] + vs.VITALSIGN_FIELDS


class Reception(models.Model):
    _name = "ni.reception"
    _description = "Reception"
    _inherit = [
        "ni.observation.vitalsign.mixin",
        "ni.observation.bloodgroup.mixin",
        "image.mixin",
    ]
    _rec_name = "encounter_identifier"
    _order = "create_date desc"

    @api.model
    def _default_image(self):
        with file_open("ni_patient/static/src/img/default_image.png", "rb") as f:
            return base64.b64encode(f.read())

    company_id = fields.Many2one(
        "res.company", default=lambda self: self.env.company, required=True
    )
    partner_id = fields.Many2one("res.partner")
    patient_id = fields.Many2one("ni.patient", check_company=True)
    patient_age = fields.Integer(related="patient_id.age")
    title_id = fields.Many2one("res.partner.title")
    name = fields.Char(copy=False, required=True)
    image_1920 = fields.Image(default=lambda self: self._default_image())
    gender = fields.Selection(
        [("male", "Male"), ("female", "Female")], required=True, default="male"
    )
    street = fields.Char()
    street2 = fields.Char()
    city = fields.Char()
    state_id = fields.Many2one("res.country.state")
    zip = fields.Char()
    country_id = fields.Many2one(
        "res.country", default=lambda self: self.env.company.country_id
    )
    email = fields.Char()
    mobile = fields.Char()
    phone = fields.Char()
    identification_id = fields.Char()
    nationality_id = fields.Many2one(
        "res.country", default=lambda self: self.env.company.country_id
    )
    birthdate = fields.Date()
    coverage_type_ids = fields.Many2many(
        "ni.coverage.type", "ni_reception_coverage_type", string="Coverage"
    )

    period_start = fields.Datetime(
        "Encounter Start", default=fields.Datetime.now, required=True
    )
    class_id = fields.Many2one("ni.encounter.class", required=True)
    chief_complaint = fields.Text()
    reason_ids = fields.Many2many(
        "ni.encounter.reason", "ni_reception_reason", "reception_id", "reason_id"
    )
    condition_problem_ids = fields.Many2many(
        "ni.condition.code",
        "ni_reception_condition",
        "reception_id",
        "code_id",
        "Chronic Condition",
    )
    allergy_code_ids = fields.Many2many(
        "ni.allergy.code",
        "ni_reception_allergy",
        "reception_id",
        "code_id",
        "Allergy",
    )
    priority = fields.Selection(
        [
            ("routine", "Routine"),
            ("urgent", "Urgent"),
            ("asap", "ASAP"),
            ("stat", "STAT"),
        ],
        "Triage",
        default="routine",
        required=True,
    )

    encounter_identifier_type = fields.Selection(
        [("auto", "Auto Generate"), ("manual", "Manual")],
        default="auto",
        required=True,
        copy=False,
    )
    encounter_identifier = fields.Char("Encounter No.", copy=False)
    encounter_id = fields.Many2one("ni.encounter", check_company=True, copy=False)
    department_id = fields.Many2one("hr.department", check_company=True)
    performer_id = fields.Many2one("hr.employee", check_company=True)

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("in-progress", "In-Progress"),
            ("finished", "Completed"),
        ],
        string="Status",
        readonly=True,
        copy=False,
        index=True,
        default="draft",
    )

    @api.onchange("title_id")
    def _onchange_title_id(self):
        if self.title_id and self.title_id.gender:
            self.gender = self.title_id.gender

    @api.onchange("performer_id")
    def _onchange_performer_id(self):
        if self.performer_id and self.department_id != self.performer_id.department_id:
            self.department_id = self.performer_id.department_id

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        if self.partner_id:
            data = self.partner_id.copy_data({"name": self.partner_id.name})[0]
            vals = {key: val for key, val in data.items() if key in self._fields.keys()}
            vals["company_id"] = self.company_id.id
            patient_id = self.partner_id.patient_ids.filtered(
                lambda i: i.company_id == self.company_id
            )
            if patient_id:
                vals |= {
                    "patient_id": patient_id.id,
                    "identification_id": patient_id.identification_id,
                    "allergy_code_ids": [
                        fields.Command.set(patient_id.allergy_ids.code_id.ids)
                    ],
                    "condition_problem_ids": [
                        fields.Command.set(patient_id.condition_problem_ids.code_id.ids)
                    ],
                }
                if patient_id.encounter_ids:
                    enc = patient_id.encounter_ids[-1]
                    vals |= {
                        "body_height": enc.body_height,
                        "body_weight": enc.body_weight,
                    }
            else:
                vals |= {"patient_id": None}
            self.update(vals)
        else:
            self.patient_id = None

    def action_submit(self):
        self.ensure_one()
        if self.encounter_id:
            return self.action_view_encounter()
        if not self.patient_id and self.partner_id:
            # Reuse the partner's patient in this company, so we do not create a
            # duplicate patient record
            self.patient_id = self.partner_id.patient_ids.filtered(
                lambda i: i.company_id == self.company_id
            )

        if not self.patient_id or self.patient_id.company_id != self.company_id:
            patient = self.env["ni.patient"].sudo().create(self.patient_data())
            self.patient_id = patient
            _logger.info(
                "Created ni.patient[%d] with res.partner[%d]",
                self.patient_id.id,
                self.patient_id.partner_id.id,
            )
        else:
            self._add_patient_allergies_and_conditions()
        if not self.patient_id:
            raise ValidationError(
                self.env._(
                    "Create patient process went wrong, please contact administrator."
                )
            )

        enc = self.env["ni.encounter"].sudo().create(self.encounter_data())[0]
        self.write(
            {
                "encounter_id": enc.id,
                "encounter_identifier": enc.identifier,
                "state": "in-progress",
            }
        )
        return self.action_view_encounter()

    def action_view_encounter(self):
        self.ensure_one()
        return {
            "name": self.encounter_id.identifier,
            "type": "ir.actions.act_window",
            "res_model": "ni.encounter",
            "res_id": self.encounter_id.id,
            "target": "main"
            if self.env.user.has_group("ni_patient.group_user")
            else "current",
            "views": [[False, "form"]],
        }

    def _add_patient_allergies_and_conditions(self):
        """Add the allergies and chronic conditions picked at reception that the
        existing patient does not have yet."""
        patient = self.patient_id.sudo()
        vals = {}
        allergy_codes = self.allergy_code_ids - patient.allergy_ids.code_id
        if allergy_codes:
            vals["allergy_ids"] = self._get_allergy_data(allergy_codes)
        condition_codes = (
            self.condition_problem_ids - patient.condition_problem_ids.code_id
        )
        if condition_codes:
            # A patient has one condition per code: a code the patient already has
            # as an encounter diagnosis goes on the problem list as it is.
            existing = patient.condition_ids.filtered(
                lambda c: c.code_id in condition_codes
            )
            existing.is_problem = True
            new_codes = condition_codes - existing.code_id
            if new_codes:
                vals["condition_ids"] = self._get_condition_data(new_codes)
        if vals:
            patient.write(vals)

    def _get_condition_data(self, codes=None):
        codes = self.condition_problem_ids if codes is None else codes
        return [
            fields.Command.create({"name": c.name, "code_id": c.id, "is_problem": True})
            for c in codes
        ]

    def _get_allergy_data(self, codes=None):
        codes = self.allergy_code_ids if codes is None else codes
        return [
            fields.Command.create({"code_id": c.id, "category": c.category})
            for c in codes
        ]

    def patient_data(self):
        vals = self.copy_data(
            {
                "name": self.name,
                "condition_ids": self._get_condition_data(),
                "allergy_ids": self._get_allergy_data(),
            }
        )
        return [
            {k: v for k, v in d.items() if k in self._get_patient_field()} for d in vals
        ]

    @api.model
    def _get_patient_field(self):
        return PATIENT_FIELD

    def encounter_data(self):
        vals = self.copy_data({"identifier": self.encounter_identifier or "New"})
        return [
            {k: v for k, v in d.items() if k in self._get_encounter_field()}
            for d in vals
        ]

    @api.model
    def _get_encounter_field(self):
        return ENCOUNTER_FIELD
