#  Copyright (c) 2026 NSTDA

from odoo import Command
from odoo.tests import Form, TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestCareplanWizard(TransactionCase):
    """Care plan from the wizard: diagnosis, template, goals and activities."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.patient = env["ni.patient"].create(
            {"partner_id": env["res.partner"].create({"name": "Careplan P."}).id}
        )
        cls.obs_category = env["ni.observation.category"].create(
            {"name": "Careplan Vital"}
        )
        cls.obs_type = env["ni.observation.type"].create(
            {
                "name": "Careplan Systolic",
                "code": "test-careplan-systolic",
                "category_id": cls.obs_category.id,
                "value_type": "float",
                "min": 0,
                "max": 300,
            }
        )
        cls.other_type = env["ni.observation.type"].create(
            {
                "name": "Careplan Diastolic",
                "code": "test-careplan-diastolic",
                "category_id": cls.obs_category.id,
                "value_type": "float",
                "min": 0,
                "max": 200,
            }
        )
        cls.observation = env["ni.observation"].create(
            {
                "patient_id": cls.patient.id,
                "type_id": cls.obs_type.id,
                "occurrence": "2026-01-01 00:00:00",
                "value_float": 150.0,
            }
        )
        cls.other_observation = env["ni.observation"].create(
            {
                "patient_id": cls.patient.id,
                "type_id": cls.other_type.id,
                "occurrence": "2026-01-01 00:00:00",
                "value_float": 95.0,
            }
        )
        cls.code = env["ni.condition.code"].create(
            {"name": "Careplan Hypertension", "code": "CP-HT"}
        )
        cls.condition = env["ni.condition"].create(
            {
                "patient_id": cls.patient.id,
                "name": cls.code.name,
                "code_id": cls.code.id,
                "clinical_state": "active",
            }
        )
        cls.goal_code = env["ni.goal.code"].create(
            {
                "name": "Lower the blood pressure",
                "observation_type_id": cls.obs_type.id,
                "target_type": "fix",
                "target_fix_min": 90,
                "target_fix_max": 130,
                "condition_code_ids": [Command.set(cls.code.ids)],
            }
        )
        cls.medication = env["ni.medication"].create({"name": "Careplan Amlodipine"})
        cls.template = env["ni.careplan.template"].create(
            {
                "name": "Hypertension plan",
                "condition_code_ids": [Command.set(cls.code.ids)],
                "goal_code_ids": [Command.set(cls.goal_code.ids)],
                "observation_type_ids": [Command.set(cls.obs_type.ids)],
                "service_request_ids": [Command.create({"name": "Home visit"})],
                "medication_request_ids": [
                    Command.create(
                        {
                            "name": cls.medication.name,
                            "medication_id": cls.medication.id,
                            "quantity": 30,
                            "dose": 1,
                            "timing_frequency": 2,
                            "timing_period": 1,
                            "timing_tod": [
                                Command.create({"start_time": 8.0, "end_time": 9.0})
                            ],
                        }
                    )
                ],
            }
        )

    def _run_wizard(self, draft=False):
        wizard = self.env["ni.careplan.wizard"].create(
            {
                "patient_id": self.patient.id,
                "condition_ids": [Command.set(self.condition.ids)],
                "template_id": self.template.id,
            }
        )
        wizard.action_next_step1_to_2()
        wizard.action_next_step2_to_3()
        wizard.action_next_step3_to_4()
        wizard.action_next_step4_to_5()
        action = wizard.action_save_draft() if draft else wizard.action_confirm()
        return self.env["ni.careplan"].browse(action["res_id"])

    def test_wizard_builds_the_plan_from_the_template(self):
        careplan = self._run_wizard()
        self.assertEqual(careplan.state, "active")
        self.assertEqual(careplan.template_id, self.template)
        self.assertEqual(careplan.condition_ids, self.condition)
        self.assertEqual(careplan.observation_ids, self.observation)
        goal = careplan.goal_ids
        self.assertEqual(goal.code_id, self.goal_code)
        self.assertEqual(goal.observation_type_id, self.obs_type)
        self.assertEqual((goal.target_min, goal.target_max), (90, 130))
        self.assertEqual(goal.condition_ids, self.condition)
        service = careplan.service_request_ids
        self.assertEqual(service.mapped("name"), ["Home visit"])
        self.assertEqual(service.intent, "plan")
        medication = careplan.medication_request_ids
        self.assertEqual(medication.medication_id, self.medication)
        self.assertEqual(medication.quantity, 30)
        self.assertEqual(medication.intent, "plan")
        self.assertEqual(careplan.action_count, 2)

    def test_wizard_saves_a_draft(self):
        careplan = self._run_wizard(draft=True)
        self.assertEqual(careplan.state, "draft")
        self.assertEqual(len(careplan.goal_ids), 1)

    def test_plan_medication_gets_its_own_schedule(self):
        line = self.template.medication_request_ids
        timing = line.timing_id
        tod = line.timing_tod
        self.assertTrue(timing)
        self.assertEqual(len(tod), 1)

        request = self._run_wizard().medication_request_ids
        self.assertTrue(request.timing_id)
        self.assertNotEqual(request.timing_id, timing)
        self.assertEqual(request.timing_frequency, 2)
        self.assertEqual(len(request.timing_tod), 1)
        self.assertNotEqual(request.timing_tod, tod)
        self.assertEqual(request.timing_tod.start_time, 8.0)

        # the template keeps its own schedule, also after editing the plan
        request.write(
            {
                "timing_frequency": 3,
                "timing_tod": [
                    Command.update(request.timing_tod.id, {"start_time": 10.0})
                ],
            }
        )
        self.assertEqual(line.timing_id, timing)
        self.assertEqual(line.timing_frequency, 2)
        self.assertEqual(line.timing_tod, tod)
        self.assertEqual(tod.timing_id, timing)
        self.assertEqual(tod.start_time, 8.0)

    def test_template_medication_copy_has_its_own_schedule(self):
        line = self.template.medication_request_ids
        copy = line.copy({"template_id": self.template.id})
        self.assertNotEqual(copy.timing_id, line.timing_id)
        self.assertEqual(copy.timing_frequency, 2)
        self.assertEqual(copy.timing_tod.start_time, 8.0)
        self.assertNotEqual(copy.timing_tod, line.timing_tod)
        self.assertEqual(len(line.timing_tod), 1)

    def test_template_medication_lines_copy_together(self):
        line = self.template.medication_request_ids
        lines = line | line.copy({"template_id": self.template.id})
        copies = lines.copy({"template_id": self.template.id})
        self.assertEqual(len(copies), 2)
        timings = (lines | copies).mapped("timing_id")
        self.assertEqual(len(timings), 4)
        self.assertEqual(copies.mapped("timing_frequency"), [2, 2])
        self.assertEqual(len(copies.mapped("timing_tod")), 2)
        self.assertEqual(len(line.timing_tod), 1)

    def test_completed_plan_is_read_only(self):
        careplan = self.env["ni.careplan"].create(
            {
                "patient_id": self.patient.id,
                "condition_ids": [Command.set(self.condition.ids)],
            }
        )
        careplan.action_confirm()
        # an active plan: diagnosis and goals can change, the period cannot
        with Form(careplan) as form:
            form.condition_ids.remove(id=self.condition.id)
            with self.assertRaises(AssertionError):
                form.period_start = "2026-02-01 00:00:00"
        careplan.condition_ids = [Command.set(self.condition.ids)]
        careplan.state = "completed"
        with Form(careplan) as form:
            with self.assertRaises(AssertionError):
                form.condition_ids.remove(id=self.condition.id)
            with self.assertRaises(AssertionError):
                form.achievement_id = self.env["ni.goal.achievement"].search(
                    [], limit=1
                )
        self.assertEqual(careplan.condition_ids, self.condition)

    def test_evidence_is_kept_when_the_plan_is_read(self):
        category = self.env["ni.careplan.category"].create(
            {
                "name": "Careplan Evidence",
                "observation_category_ids": [Command.set(self.obs_category.ids)],
            }
        )
        careplan = self.env["ni.careplan"].create(
            {
                "patient_id": self.patient.id,
                "category_id": category.id,
                "observation_ids": [Command.set(self.observation.ids)],
            }
        )
        careplan.invalidate_recordset()
        self.assertEqual(
            set(careplan.patient_observation_ids.ids),
            set((self.observation | self.other_observation).ids),
        )
        self.assertEqual(careplan.observation_ids, self.observation)

    def test_category_suggests_the_latest_evidence(self):
        category = self.env["ni.careplan.category"].create(
            {
                "name": "Careplan Evidence",
                "observation_category_ids": [Command.set(self.obs_category.ids)],
            }
        )
        form = Form(self.env["ni.careplan"])
        form.patient_id = self.patient
        form.category_id = category
        careplan = form.save()
        self.assertEqual(
            careplan.observation_ids, self.observation | self.other_observation
        )
