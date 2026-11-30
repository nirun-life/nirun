#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase


class TestMedicationDisplayName(TransactionCase):
    """Display names that replaced name_get at 17.0."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.patient = cls.env["ni.patient"].create(
            {"partner_id": cls.env["res.partner"].create({"name": "Name P."}).id}
        )
        cls.medication = cls.env["ni.medication"].create({"name": "Amoxicillin"})

    def test_ingredient(self):
        ingredient = self.env["ni.medication.ingredient"].create(
            {
                "name": "Amoxicillin",
                "strength_numerator": 500,
                "strength_numerator_unit": self.env.ref("ni_medication.uom_mg").id,
                "medication_id": self.medication.id,
            }
        )
        self.assertEqual(ingredient.display_name, "Amoxicillin 500.0 mg")

    def test_dosage_context(self):
        dosage = self.env["ni.medication.dosage"].create(
            {
                "dose": 1,
                "dose_unit_id": self.env.ref("ni_medication.uom_tablets").id,
                "text": "Shake well",
                "additional_ids": [
                    (0, 0, {"name": "May cause drowsiness"}),
                ],
            }
        )
        name = dosage.display_name
        self.assertNotIn("Shake well", name)
        with_text = dosage.with_context(show_text=True).display_name
        self.assertIn("Shake well", with_text)
        self.assertNotIn("drowsiness", with_text)
        with_all = dosage.with_context(
            show_text=True, show_additional=True
        ).display_name
        self.assertIn("drowsiness", with_all)
        self.assertTrue(with_all.startswith(name))

    def test_statement_context(self):
        statement = self.env["ni.medication.statement"].create(
            {
                "name": "Amoxicillin",
                "medication_id": self.medication.id,
                "patient_id": self.patient.id,
            }
        )
        self.assertEqual(statement.display_name, "Amoxicillin")
        shown = statement.with_context(show_patient=True).display_name
        self.assertIn("Name P.", shown)
        self.assertTrue(shown.endswith(", Amoxicillin"))
