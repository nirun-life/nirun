#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestDisability(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.status_type = ref("l10n_th_ni_patient_disability.type_disability_status")
        cls.type_type = ref("l10n_th_ni_patient_disability.type_disability_type_th")
        cls.disabled = ref("l10n_th_ni_patient_disability.disabled")
        cls.not_disabled = ref("l10n_th_ni_patient_disability.not_disabled")
        cls.vision = ref("l10n_th_ni_patient_disability.th_dis_vision")
        cls.mobility = ref("l10n_th_ni_patient_disability.th_dis_mobility")
        cls.patient = cls.env["ni.patient"].create({"name": "Disability Patient"})
        cls.encounter_class = ref("ni_patient.class_AMB")

    def _observe(self, type_, occurrence, **vals):
        return self.env["ni.observation"].create(
            dict(
                {
                    "patient_id": self.patient.id,
                    "type_id": type_.id,
                    "occurrence": occurrence,
                },
                **vals,
            )
        )

    def test_latest_status_and_types(self):
        self.assertFalse(self.patient.has_disability)
        self._observe(
            self.status_type, "2026-01-01 08:00:00", value_code_id=self.disabled.id
        )
        self._observe(
            self.type_type,
            "2026-01-01 08:00:00",
            value_code_ids=[(6, 0, self.vision.ids)],
        )
        self._observe(
            self.type_type,
            "2026-02-01 08:00:00",
            value_code_ids=[(6, 0, (self.vision | self.mobility).ids)],
        )
        self.assertTrue(self.patient.has_disability)
        self.assertEqual(self.patient.disability_type_ids, self.vision | self.mobility)
        patients = self.env["ni.patient"].search([("has_disability", "=", True)])
        self.assertIn(self.patient, patients)

        # a newer "not disabled" status wins; an older one does not
        self._observe(
            self.status_type, "2025-12-01 08:00:00", value_code_id=self.not_disabled.id
        )
        self.assertTrue(self.patient.has_disability)
        self._observe(
            self.status_type, "2026-03-01 08:00:00", value_code_id=self.not_disabled.id
        )
        self.assertFalse(self.patient.has_disability)

    def test_aborted_status_is_ignored(self):
        status = self._observe(
            self.status_type, "2026-01-01 08:00:00", value_code_id=self.disabled.id
        )
        self.assertTrue(self.patient.has_disability)
        status.state = "abort"
        self.assertFalse(self.patient.has_disability)

    def test_encounter_priority_for_a_disabled_patient(self):
        self._observe(
            self.status_type, "2026-01-01 08:00:00", value_code_id=self.disabled.id
        )
        self.patient.company_id.disability_encounter_priority = "urgent"
        encounters = self.env["ni.encounter"].with_context(
            default_patient_id=self.patient.id,
            default_class_id=self.encounter_class.id,
        )
        self.assertEqual(encounters.default_get(["priority"])["priority"], "urgent")

        # no company setting: the usual default
        self.patient.company_id.disability_encounter_priority = False
        self.assertEqual(encounters.default_get(["priority"])["priority"], "routine")

    def test_encounter_priority_for_other_patients(self):
        self.patient.company_id.disability_encounter_priority = "urgent"
        encounters = self.env["ni.encounter"].with_context(
            default_patient_id=self.patient.id,
            default_class_id=self.encounter_class.id,
        )
        self.assertEqual(encounters.default_get(["priority"])["priority"], "routine")
