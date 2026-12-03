#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestEncounterCoverage(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.ucs = ref("l10n_th_ni_coverage.cov_UCS")
        cls.ofc = ref("l10n_th_ni_coverage.cov_OFC")
        cls.patient = cls.env["ni.patient"].create(
            {
                "name": "Coverage Patient",
                "coverage_type_ids": [(6, 0, (cls.ucs | cls.ofc).ids)],
            }
        )
        cls.encounter = cls.env["ni.encounter"].create(
            {"patient_id": cls.patient.id, "class_id": ref("ni_patient.class_AMB").id}
        )

    def test_thai_coverage_types(self):
        self.assertEqual(self.ucs.code, "UCS")
        self.assertGreater(
            self.env["ni.coverage.type"].search_count(
                [("code", "in", ["BFC", "DIS", "GOF", "LGO", "OFC", "UCS"])]
            ),
            5,
        )

    def test_first_coverage_is_used(self):
        self.encounter._onchange_patient_coverage()
        self.assertEqual(
            self.encounter.coverage_type_id, self.encounter.coverage_type_ids[0]
        )

    def test_chosen_coverage_is_kept(self):
        self.encounter.coverage_type_id = self.ofc
        self.encounter._onchange_patient_coverage()
        self.assertEqual(self.encounter.coverage_type_id, self.ofc)

    def test_coverage_that_no_longer_applies(self):
        self.encounter.coverage_type_id = self.ofc
        self.patient.coverage_type_ids = [(6, 0, self.ucs.ids)]
        self.encounter._onchange_patient_coverage()
        self.assertEqual(self.encounter.coverage_type_id, self.ucs)
        self.patient.coverage_type_ids = [(5, 0, 0)]
        self.encounter._onchange_patient_coverage()
        self.assertFalse(self.encounter.coverage_type_id)
