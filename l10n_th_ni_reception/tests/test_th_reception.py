#  Copyright (c) 2026 NSTDA

from odoo.tests import Form, TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestThaiReception(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.th = ref("base.th")
        cls.laos = ref("base.la")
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

    def test_city_sets_the_country(self):
        for country in (self.laos, self.env["res.country"]):
            # created with the city: the city's country wins over the default
            rec = self._reception(country_id=country.id, city_id=self.city.id)
            self.assertEqual((rec.country_id, rec.state_id), (self.th, self.krabi))
            # the city picked later
            rec = self._reception(country_id=country.id)
            self.assertEqual(rec.country_id, country)
            rec.city_id = self.city
            self.assertEqual((rec.country_id, rec.zip), (self.th, "81210"))

    def test_city_picked_on_the_form(self):
        self.env.company.country_id = self.laos
        form = Form(self.env["ni.reception"])
        form.name = "Thai Reception"
        form.class_id = self.enc_class
        form.city_id = self.city
        rec = form.save()
        self.assertEqual((rec.country_id, rec.state_id), (self.th, self.krabi))
        self.assertEqual(rec.zip, "81210")
        rec.action_submit()
        patient = rec.patient_id
        self.assertEqual((patient.city_id, patient.zip), (self.city, "81210"))
        self.assertEqual((patient.country_id, patient.state_id), (self.th, self.krabi))

    def test_typed_address_without_a_city(self):
        rec = self._reception(
            country_id=self.laos.id, street2="Unit 2", city="Vientiane", zip="01000"
        )
        self.assertEqual(
            (rec.street2, rec.city, rec.zip, rec.country_id),
            ("Unit 2", "Vientiane", "01000", self.laos),
        )
        rec.action_submit()
        patient = rec.patient_id
        self.assertFalse(patient.city_id)
        self.assertEqual(
            (patient.street2, patient.city, patient.zip, patient.country_id),
            ("Unit 2", "Vientiane", "01000", self.laos),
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
