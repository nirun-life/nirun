#  Copyright (c) 2026 NSTDA
"""The patient onchange of a new encounter does not search with a NewId."""

from odoo import fields
from odoo.tests import Form, TransactionCase


class TestEncounterNewRecord(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        partner = cls.env["res.partner"].create({"name": "Onchange Test Patient"})
        cls.patient = cls.env["ni.patient"].create({"partner_id": partner.id})
        cls.encounter_class = cls.env.ref("ni_patient.class_AMB")

    def _new_encounter_form(self):
        form = Form(self.env["ni.encounter"])
        form.patient_id = self.patient
        form.class_id = self.encounter_class
        form.period_start = fields.Datetime.now()
        return form

    def test_new_encounter_form_no_newid_domain(self):
        with self.assertNoLogs("odoo", level="WARNING"):
            self._new_encounter_form()

    def test_new_encounter_form_finds_active_encounter(self):
        active = self.env["ni.encounter"].create(
            {
                "patient_id": self.patient.id,
                "class_id": self.encounter_class.id,
                "period_start": fields.Datetime.now(),
            }
        )
        with self.assertLogs("odoo", level="WARNING") as logs:
            self._new_encounter_form()
        self.assertEqual(len(logs.output), 1, logs.output)
        self.assertIn(active.name, logs.output[0])
        self.assertNotIn("NewId", logs.output[0])
