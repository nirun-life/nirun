#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestTmt(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.gpu = cls.env.ref("l10n_th_ni_medication_tmt.system_tmt_gpu")
        cls.mg = cls.env.ref("ni_medication.uom_mg")
        cls.tablet = cls.env.ref("ni_medication.uom_tablet")
        cls.Medication = cls.env["ni.medication"]

    def test_gpu_name_sets_the_system(self):
        # name is stored on the product template, so create does not run the
        # check; call it as the module's own code would
        med = self.Medication.create({"name": "paracetamol 500 mg tablet (GPU)"})
        med._check_system()
        self.assertEqual(med.system_id, self.gpu)

    def test_gpu_strength(self):
        med = self.Medication.create(
            {"name": "paracetamol, 500 mg tablet (GPU)", "system_id": self.gpu.id}
        )
        med._process_name()
        self.assertEqual(med.amount_numerator, 500)
        self.assertEqual(med.amount_numerator_unit, self.mg)
        self.assertEqual(med.amount_denominator, 1)
        self.assertEqual(med.amount_denominator_unit, self.tablet)

    def test_gpu_name_without_a_number(self):
        med = self.Medication.create(
            {"name": "cream, some tube (GPU)", "system_id": self.gpu.id}
        )
        med._process_name()
        self.assertFalse(med.amount_denominator_unit)

    def test_unit_matches_the_whole_name(self):
        unit = self.Medication._search_unit("MG")
        self.assertEqual(unit, self.mg)
        self.assertNotIn(self.mg, self.Medication._search_unit("g"))

    def test_missing_unit_is_created_as_a_count_unit(self):
        unit = self.Medication._search_unit("sampleblister")
        self.assertEqual(unit.name, "sampleblister")
        self.assertEqual(unit.relative_uom_id, self.env.ref("uom.product_uom_unit"))
        self.assertEqual(unit.relative_factor, 1)
        self.assertEqual(self.Medication._search_unit("sampleblister"), unit)
