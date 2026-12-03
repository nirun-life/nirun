#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestThaiReception(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.th = ref("base.th")
        cls.krabi = cls.env["res.country.state"].search(
            [("country_id", "=", cls.th.id), ("code", "=", "TH-81")], limit=1
        )
        cls.city = cls.env["res.city"].create(
            {
                "name": "ต.อ่าวนาง, อ.เมืองกระบี่",
                "state_id": cls.krabi.id,
                "country_id": cls.th.id,
            }
        )
        cls.zip = cls.env["res.city.zip"].create(
            {"name": "81210", "city_id": cls.city.id}
        )
        cls.ucs = ref("l10n_th_ni_coverage.cov_UCS")
        cls.ofc = ref("l10n_th_ni_coverage.cov_OFC")
        cls.enc_class = ref("ni_patient.class_AMB")

    def _reception(self, **vals):
        return self.env["ni.reception"].create(
            dict({"name": "Thai Reception", "class_id": self.enc_class.id}, **vals)
        )

    def test_address_from_the_location(self):
        rec = self._reception(country_id=self.th.id, zip_id=self.zip.id)
        self.assertEqual(rec.city_id, self.city)
        self.assertEqual((rec.street2, rec.city), ("ต.อ่าวนาง", "อ.เมืองกระบี่"))
        self.assertEqual(rec.zip, "81210")
        self.assertEqual(rec.state_id, self.krabi)

    def test_first_coverage_is_used(self):
        rec = self._reception(coverage_type_ids=[(6, 0, (self.ucs | self.ofc).ids)])
        self.assertEqual(rec.coverage_type_id, rec.coverage_type_ids[0])

    def test_picked_coverage_is_kept(self):
        rec = self._reception(coverage_type_ids=[(6, 0, self.ucs.ids)])
        rec.coverage_type_id = self.ofc
        rec.coverage_type_ids = [(6, 0, (self.ucs | self.ofc).ids)]
        self.assertEqual(rec.coverage_type_id, self.ofc)

    def test_no_coverage(self):
        rec = self._reception(coverage_type_ids=[(6, 0, self.ucs.ids)])
        rec.coverage_type_ids = [(5, 0, 0)]
        self.assertFalse(rec.coverage_type_id)
        self.assertFalse(rec.coverage_type_ids)

    def test_submit_keeps_address_and_coverage(self):
        rec = self._reception(
            country_id=self.th.id,
            zip_id=self.zip.id,
            coverage_type_id=self.ofc.id,
        )
        rec.action_submit()
        patient, encounter = rec.patient_id, rec.encounter_id
        self.assertEqual(patient.zip_id, self.zip)
        self.assertEqual(patient.city_id, self.city)
        self.assertEqual((patient.street2, patient.zip), ("ต.อ่าวนาง", "81210"))
        self.assertEqual(encounter.coverage_type_id, self.ofc)
        # the coverage picked on the reception is the patient's coverage too
        self.assertIn(self.ofc, patient.coverage_type_ids)

    def test_submit_adds_coverage_to_an_existing_patient(self):
        patient = self.env["ni.patient"].create(
            {
                "name": "Existing Patient",
                "coverage_type_ids": [(6, 0, self.ucs.ids)],
            }
        )
        rec = self._reception(patient_id=patient.id, coverage_type_id=self.ofc.id)
        rec.action_submit()
        self.assertEqual(rec.patient_id, patient)
        self.assertEqual(rec.encounter_id.coverage_type_id, self.ofc)
        # the coverage picked here is added; the patient's own is kept
        self.assertEqual(patient.coverage_type_ids, self.ucs | self.ofc)
