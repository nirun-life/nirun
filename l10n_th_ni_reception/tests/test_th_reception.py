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
        cls.city = ref("l10n_th_base_address.city_th_810116_81210")
        cls.ucs = ref("l10n_th_ni_coverage.cov_UCS")
        cls.ofc = ref("l10n_th_ni_coverage.cov_OFC")
        cls.enc_class = ref("ni_patient.class_AMB")

    def _reception(self, **vals):
        return self.env["ni.reception"].create(
            dict({"name": "Thai Reception", "class_id": self.enc_class.id}, **vals)
        )

    def test_address_from_the_location(self):
        rec = self._reception(country_id=self.th.id, city_id=self.city.id)
        self.assertEqual(rec.city_id, self.city)
        self.assertEqual((rec.street2, rec.city), ("ต.อ่าวนาง", "อ.เมืองกระบี่"))
        self.assertEqual(rec.zip, "81210")
        self.assertEqual(rec.state_id, self.krabi)

    def test_typed_address_without_a_city(self):
        rec = self._reception(street2="Unit 2", city="Vientiane", zip="01000")
        self.assertEqual(
            (rec.street2, rec.city, rec.zip), ("Unit 2", "Vientiane", "01000")
        )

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
            city_id=self.city.id,
            coverage_type_id=self.ofc.id,
        )
        rec.action_submit()
        patient, encounter = rec.patient_id, rec.encounter_id
        self.assertEqual(patient.city_id, self.city)
        self.assertEqual((patient.street2, patient.zip), ("ต.อ่าวนาง", "81210"))
        self.assertEqual(encounter.coverage_type_id, self.ofc)
        # the coverage picked on the reception is the patient's coverage too
        self.assertIn(self.ofc, patient.coverage_type_ids)
