#  Copyright (c) 2026 NSTDA
"""A new encounter form does not search with a NewId (logged as a warning)."""

from odoo import fields
from odoo.tests import Form, TransactionCase


class TestEncounterNewRecord(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        partner = cls.env["res.partner"].create({"name": "Onchange Test Patient"})
        cls.patient = cls.env["ni.patient"].create({"partner_id": partner.id})
        cls.encounter_class = cls.env.ref("ni_patient.class_AMB")

    def test_new_encounter_form_no_newid_domain(self):
        with self.assertNoLogs("odoo", level="WARNING"):
            form = Form(self.env["ni.encounter"])
            form.patient_id = self.patient
            form.class_id = self.encounter_class
            form.period_start = fields.Datetime.now()
        self.assertEqual(form.observation_latest_vital_sign_count, 0)
        self.assertEqual(form.observation_latest_lab_count, 0)

    def test_new_record_uses_origin_observations(self):
        encounter = self.env["ni.encounter"].create(
            {
                "patient_id": self.patient.id,
                "class_id": self.encounter_class.id,
                "period_start": fields.Datetime.now(),
            }
        )
        encounter.write({"body_weight": 60.0})
        self.env.flush_all()
        self.assertTrue(encounter.observation_latest_vital_sign_count)
        with self.assertNoLogs("odoo", level="WARNING"):
            draft = self.env["ni.encounter"].new(origin=encounter)
            self.assertEqual(
                draft.observation_latest_vital_sign_ids._origin,
                encounter.observation_latest_vital_sign_ids,
            )
