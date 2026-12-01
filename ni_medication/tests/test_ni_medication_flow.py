#  Copyright (c) 2026 NSTDA

from odoo import Command
from odoo.tests import Form, TransactionCase, new_test_user


class TestMedicationFlow(TransactionCase):
    """Request, dispense and statement behaviour kept across versions."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.patient = cls.env["ni.patient"].create(
            {"partner_id": cls.env["res.partner"].create({"name": "Med P."}).id}
        )
        cls.encounter = cls.env["ni.encounter"].create(
            {
                "patient_id": cls.patient.id,
                "class_id": cls.env.ref("ni_patient.class_AMB").id,
            }
        )
        cls.medication = cls.env["ni.medication"].create(
            {
                "name": "Paracetamol 500 mg",
                "amount_numerator": 500,
                "amount_numerator_unit": cls.env.ref("ni_medication.uom_mg").id,
                "amount_denominator_unit": cls.env.ref("ni_medication.uom_tablets").id,
            }
        )

    def _vals(self, **extra):
        vals = {
            "name": self.medication.name,
            "medication_id": self.medication.id,
            "patient_id": self.patient.id,
            "encounter_id": self.encounter.id,
            "quantity": 10,
            "dose": 1,
        }
        vals.update(extra)
        return vals

    def test_dispense_create_sets_handed_over_for_each_record(self):
        dispenses = self.env["ni.medication.dispense"].create(
            [self._vals(state="completed"), self._vals(state="completed")]
        )
        self.assertTrue(all(dispenses.mapped("occurrence")))

    def test_dispense_create_keeps_given_handed_over(self):
        dispense = self.env["ni.medication.dispense"].create(
            self._vals(state="completed", occurrence="2026-01-02 03:04:05")
        )
        self.assertEqual(str(dispense.occurrence), "2026-01-02 03:04:05")

    def test_request_copy_data_per_record(self):
        requests = self.env["ni.medication.request"].create(
            [
                self._vals(timing_frequency=2, timing_period=1),
                self._vals(timing_frequency=3, timing_period=2),
            ]
        )
        self.assertTrue(all(requests.mapped("timing_id")))
        for request in requests:
            timing = self.env["ni.timing.timing"].browse(
                request.copy_data()[0]["timing_id"]
            )
            self.assertNotEqual(timing, request.timing_id)
            self.assertEqual(timing.frequency, request.timing_frequency)
            self.assertEqual(timing.period, request.timing_period)

    def test_request_action_dispense_prefills_the_dispense(self):
        request = self.env["ni.medication.request"].create(
            self._vals(timing_frequency=2)
        )
        action = request.action_dispense()
        self.assertEqual(action["res_model"], "ni.medication.dispense")
        ctx = action["context"]
        self.assertEqual(ctx["default_medication_request_id"], request.id)
        self.assertEqual(ctx["default_medication_id"], self.medication.id)
        timing = self.env["ni.timing.timing"].browse(ctx["default_timing_id"])
        self.assertNotEqual(timing, request.timing_id)
        self.assertEqual(timing.frequency, 2)

    def test_dispense_from_the_form_keeps_the_request_timing(self):
        request = self.env["ni.medication.request"].create(
            self._vals(
                timing_frequency=2,
                timing_period=1,
                timing_tod=[Command.create({"start_time": 8.0, "end_time": 9.0})],
            )
        )
        self.env.invalidate_all()
        timing = request.timing_id
        tod = request.timing_tod
        self.assertEqual(len(tod), 1)

        action = request.action_dispense()
        dispenses = self.env["ni.medication.dispense"].with_context(**action["context"])
        dispense = Form(dispenses).save()
        self.env.invalidate_all()

        # the dispense has its own timing and time of day
        self.assertTrue(dispense.timing_id)
        self.assertNotEqual(dispense.timing_id, timing)
        self.assertEqual(dispense.timing_frequency, 2)
        self.assertEqual(len(dispense.timing_tod), 1)
        self.assertNotEqual(dispense.timing_tod, tod)
        self.assertEqual(dispense.timing_tod.start_time, 8.0)

        # editing the dispense leaves the prescription as it was
        dispense.write(
            {
                "timing_frequency": 3,
                "timing_tod": [
                    Command.update(dispense.timing_tod.id, {"start_time": 10.0})
                ],
            }
        )
        self.env.invalidate_all()
        self.assertEqual(request.timing_id, timing)
        self.assertEqual(timing.res_model, "ni.medication.dosage")
        self.assertEqual(timing.res_id, request.dosage_id.id)
        self.assertEqual(request.timing_frequency, 2)
        self.assertEqual(request.timing_tod, tod)
        self.assertEqual(tod.timing_id, timing)
        self.assertEqual(tod.start_time, 8.0)

    def test_dispense_from_the_form_keeps_the_whole_schedule(self):
        monday = self.env.ref("ni_timing.Mon")
        tuesday = self.env.ref("ni_timing.Tue")
        before_meal = self.env.ref("ni_timing.AC")
        request = self.env["ni.medication.request"].create(
            self._vals(timing_type="custom")
        )
        timing = request.timing_id
        timing.write(
            {
                "offset": 30,
                "repeat_type": "dow",
                "day_of_week": [Command.set(monday.ids)],
                "when": [Command.set(before_meal.ids)],
                "bound_start": "2026-12-01 00:00:00",
                "bound_end": "2026-12-08 00:00:00",
            }
        )
        self.env.invalidate_all()

        action = request.action_dispense()
        dispenses = self.env["ni.medication.dispense"].with_context(**action["context"])
        dispense = Form(dispenses).save()
        self.env.invalidate_all()

        copy = dispense.timing_id
        self.assertNotEqual(copy, timing)
        self.assertEqual(copy.repeat_type, "dow")
        self.assertEqual(copy.day_of_week, monday)
        self.assertEqual(copy.when, before_meal)
        self.assertEqual(copy.offset, 30)
        self.assertEqual(str(copy.bound_start), "2026-12-01 00:00:00")
        self.assertEqual(str(copy.bound_end), "2026-12-08 00:00:00")
        self.assertEqual(copy.res_model, "ni.medication.dosage")
        self.assertEqual(copy.res_id, dispense.dosage_id.id)

        # editing the dispense schedule leaves the prescription as it was
        copy.write(
            {
                "repeat_type": "period",
                "day_of_week": [Command.set(tuesday.ids)],
                "when": [Command.set(self.env.ref("ni_timing.PC").ids)],
                "offset": 15,
                "bound_end": "2026-12-15 00:00:00",
            }
        )
        self.env.invalidate_all()
        self.assertEqual(request.timing_id, timing)
        self.assertEqual(timing.repeat_type, "dow")
        self.assertEqual(timing.day_of_week, monday)
        self.assertEqual(timing.when, before_meal)
        self.assertEqual(timing.offset, 30)
        self.assertEqual(str(timing.bound_start), "2026-12-01 00:00:00")
        self.assertEqual(str(timing.bound_end), "2026-12-08 00:00:00")

    def _dispense_form(self, request):
        action = request.action_dispense()
        return Form(
            self.env["ni.medication.dispense"].with_context(**action["context"])
        )

    def test_meal_prescription_keeps_a_stored_event_in_the_dispense(self):
        # the event is stored on the timing and cannot be rebuilt from the
        # meal fields (no meal period), as in existing data
        before_meal = self.env.ref("ni_timing.AC")
        request = self.env["ni.medication.request"].create(
            self._vals(timing_type="meal", meal_timing="AC")
        )
        request.timing_id.write(
            {
                "repeat_type": "dow",
                "day_of_week": [Command.set(self.env.ref("ni_timing.Mon").ids)],
                "when": [Command.set(before_meal.ids)],
                "bound_start": "2026-12-01 00:00:00",
                "bound_end": "2026-12-08 00:00:00",
            }
        )
        self.env.invalidate_all()

        dispense = self._dispense_form(request).save()
        self.env.invalidate_all()
        self.assertEqual(dispense.timing_type, "meal")
        self.assertNotEqual(dispense.timing_id, request.timing_id)
        self.assertEqual(dispense.timing_id.when, before_meal)
        self.assertEqual(dispense.timing_id.repeat_type, "dow")
        self.assertEqual(request.timing_id.when, before_meal)

    def test_meal_prescription_from_the_meal_fields(self):
        breakfast = self.env.ref("ni_medication.meal_period_breakfast")
        form = Form(self.env["ni.medication.request"])
        form.medication_id = self.medication
        form.patient_id = self.patient
        form.encounter_id = self.encounter
        form.quantity = 10
        form.timing_type = "meal"
        form.meal_timing = "AC"
        form.meal_period_ids.add(breakfast)
        request = form.save()
        self.env.invalidate_all()
        before_breakfast = self.env.ref("ni_timing.ACM")
        self.assertEqual(request.timing_id.when, before_breakfast)

        form = self._dispense_form(request)
        dispense = form.save()
        self.env.invalidate_all()
        self.assertEqual(dispense.timing_id.when, before_breakfast)

        # changing the meal timing on the dispense rebuilds its events only
        form = Form(dispense)
        form.meal_timing = "PC"
        form.save()
        self.env.invalidate_all()
        self.assertEqual(dispense.timing_id.when, self.env.ref("ni_timing.PCM"))
        self.assertEqual(request.timing_id.when, before_breakfast)

    def test_quantity_display_in_batch(self):
        unit = self.medication.dose_unit_id
        self.assertTrue(unit)
        for model in ("ni.medication.request", "ni.medication.dispense"):
            records = self.env[model].create(
                [self._vals(quantity=2), self._vals(quantity=1.5)]
            )
            records.invalidate_recordset(["quantity_display"])
            self.assertEqual(
                records.mapped("quantity_display"),
                [f"2 {unit.name}", f"1.5 {unit.name}"],
                model,
            )

    def test_open_statement(self):
        action = self.medication.open_statement()
        self.assertEqual(action["res_model"], "ni.medication.statement")
        self.assertEqual(
            action["context"]["search_default_medication_id"], self.medication.id
        )

    def test_counts_follow_the_user_rights(self):
        statement_vals = self._vals()
        del statement_vals["quantity"]
        self.env["ni.medication.statement"].create(statement_vals)
        self.env["ni.medication.dispense"].create(self._vals())
        self.assertEqual(self.patient.medication_statement_count, 1)
        self.assertEqual(self.encounter.medication_dispense_count, 1)

        # a patient user without medication rights sees no count, no error
        user = new_test_user(
            self.env, login="med_count_user", groups="ni_patient.group_user"
        )
        self.assertEqual(self.patient.with_user(user).medication_statement_count, 0)
        self.assertEqual(self.encounter.with_user(user).medication_dispense_count, 0)

    def test_name_search(self):
        medications = self.env["ni.medication"]
        other = medications.create(
            {
                "name": "Ibuprofen 400 mg",
                "manufacturer_name": "Acme Pharma",
                "ingredient_ids": [(0, 0, {"name": "Ibuprofen"})],
            }
        )

        def found(name):
            return [rec_id for rec_id, _name in medications.name_search(name)]

        self.assertIn(self.medication.id, found("Paracetamol"))
        self.assertIn(other.id, found("Acme"))
        self.assertIn(other.id, found("Ibuprofen"))
        # several words: every word must be in the name
        self.assertIn(self.medication.id, found("500 Paracetamol"))
        self.assertNotIn(other.id, found("500 Paracetamol"))

    def test_microlitre_unit(self):
        mcl = self.env.ref("ni_medication.uom_mcl")
        ml = self.env.ref("ni_medication.uom_ml")
        self.assertEqual(mcl.with_context(lang="en_US").name, "mcL")
        self.assertAlmostEqual(ml._compute_quantity(1, mcl), 1000)

    def test_microgram_unit(self):
        mg = self.env.ref("ni_medication.uom_mg")
        mcg = self.env.ref("ni_medication.uom_mcg")
        self.assertAlmostEqual(mg._compute_quantity(1, mcg, round=False), 1000)

    def test_square_centimetre_unit(self):
        sq_cm = self.env.ref("ni_medication.uom_sq_cm")
        sq_m = self.env.ref("uom.product_uom_square_meter")
        self.assertAlmostEqual(sq_m._compute_quantity(1, sq_cm, round=False), 10000)
