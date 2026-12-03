#  Copyright (c) 2026 NSTDA
"""A new patient form does not search with a NewId (logged as a warning)."""

from odoo.tests import Form, TransactionCase


class TestPatientNewRecord(TransactionCase):
    def test_new_patient_form_no_newid_domain(self):
        with self.assertNoLogs("odoo", level="WARNING"):
            form = Form(self.env["ni.patient"])
            form.name = "NewId Test Patient"
        self.assertEqual(form.protected_disease_count, 0)

    def test_new_record_uses_origin(self):
        patient = self.env["ni.patient"].create(
            {"partner_id": self.env["res.partner"].create({"name": "NewId P."}).id}
        )
        with self.assertNoLogs("odoo", level="WARNING"):
            draft = self.env["ni.patient"].new(origin=patient)
            self.assertEqual(
                draft.protected_disease_count, patient.protected_disease_count
            )
