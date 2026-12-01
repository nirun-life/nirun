#  Copyright (c) 2026 NSTDA
import base64

from odoo.tests import Form, common, new_test_user


class TestNiReception(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.enc_class = cls.env["ni.encounter.class"].search([], limit=1)
        cls.drug_allergy, cls.food_allergy = cls.env["ni.allergy.code"].create(
            [
                {"name": "Penicillin", "category": "medication"},
                {"name": "Shrimp", "category": "food"},
            ]
        )
        cls.diabetes, cls.hypertension = cls.env["ni.condition.code"].create(
            [{"name": "Type II Diabetes"}, {"name": "Hypertension"}]
        )
        cls.reception_user = new_test_user(
            cls.env,
            login="reception_user",
            groups="base.group_user,ni_reception.group_user",
        )

    def _reception(self, **vals):
        return self.env["ni.reception"].create(
            dict({"name": "Reception Patient", "class_id": self.enc_class.id}, **vals)
        )

    def test_default_image(self):
        image = self.env["ni.reception"]._default_image()
        self.assertTrue(base64.b64decode(image).startswith(b"\x89PNG"))

    def test_submit_creates_patient_and_encounter(self):
        rec = self._reception(
            identification_id="1234567890123",
            mobile="0811111111",
            phone="021111111",
            email="reception@example.com",
            gender="female",
            body_weight=60,
            body_height=160,
            chief_complaint="Fever",
            allergy_code_ids=[(6, 0, self.drug_allergy.ids)],
            condition_problem_ids=[(6, 0, self.diabetes.ids)],
        )
        action = rec.action_submit()

        patient, encounter = rec.patient_id, rec.encounter_id
        self.assertEqual(action["res_model"], "ni.encounter")
        self.assertEqual(action["res_id"], encounter.id)
        self.assertEqual(rec.state, "in-progress")
        self.assertEqual(rec.encounter_identifier, encounter.identifier)
        self.assertEqual(patient.name, "Reception Patient")
        self.assertEqual(patient.gender, "female")
        self.assertEqual(patient.identification_id, "1234567890123")
        self.assertEqual(patient.mobile, "0811111111")
        self.assertEqual(patient.phone, "021111111")
        self.assertEqual(patient.email, "reception@example.com")
        self.assertEqual(patient.allergy_ids.code_id, self.drug_allergy)
        self.assertEqual(patient.allergy_ids.category, "medication")
        self.assertEqual(patient.condition_problem_ids.code_id, self.diabetes)
        self.assertEqual(encounter.patient_id, patient)
        self.assertEqual(encounter.chief_complaint, "Fever")
        self.assertEqual(encounter.body_weight, 60)
        self.assertEqual(encounter.body_height, 160)

    def test_manual_encounter_identifier(self):
        rec = self._reception(
            encounter_identifier_type="manual", encounter_identifier="AN-0001"
        )
        rec.action_submit()
        self.assertEqual(rec.encounter_id.identifier, "AN-0001")

    def test_existing_patient_gets_new_allergies_and_conditions(self):
        first = self._reception(
            allergy_code_ids=[(6, 0, self.drug_allergy.ids)],
            condition_problem_ids=[(6, 0, self.diabetes.ids)],
        )
        first.action_submit()
        patient = first.patient_id

        form = Form(self.env["ni.reception"])
        form.partner_id = patient.partner_id
        form.class_id = self.enc_class
        self.assertEqual(form.allergy_code_ids[:], self.drug_allergy)
        form.allergy_code_ids.add(self.food_allergy)
        form.condition_problem_ids.add(self.hypertension)
        second = form.save()
        second.action_submit()

        self.assertEqual(second.patient_id, patient)
        self.assertEqual(len(patient.encounter_ids), 2)
        self.assertEqual(
            patient.allergy_ids.code_id, self.drug_allergy | self.food_allergy
        )
        self.assertEqual(
            patient.condition_problem_ids.code_id, self.diabetes | self.hypertension
        )

    def test_encounter_diagnosis_code_goes_on_the_problem_list(self):
        first = self._reception()
        first.action_submit()
        patient = first.patient_id
        diagnosis = self.env["ni.encounter.diagnosis"].create(
            {
                "encounter_id": first.encounter_id.id,
                "patient_id": patient.id,
                "name": self.hypertension.name,
                "code_id": self.hypertension.id,
                "is_diagnosis": True,
                "role_id": self.env.ref("ni_condition.encounter_dx_role_ad").id,
            }
        )
        dx_condition = diagnosis.condition_id
        self.assertFalse(dx_condition.is_problem)
        self.assertFalse(patient.condition_problem_ids)

        form = Form(self.env["ni.reception"])
        form.partner_id = patient.partner_id
        form.class_id = self.enc_class
        form.condition_problem_ids.add(self.hypertension)
        form.save().action_submit()

        patient.invalidate_recordset(["condition_problem_ids"])
        self.assertEqual(patient.condition_problem_ids, dx_condition)
        self.assertTrue(dx_condition.is_problem)
        self.assertTrue(dx_condition.is_diagnosis)
        self.assertEqual(dx_condition.code_id, self.hypertension)
        self.assertEqual(diagnosis.condition_id, dx_condition)
        self.assertEqual(diagnosis.encounter_id, first.encounter_id)
        self.assertEqual(
            diagnosis.role_id, self.env.ref("ni_condition.encounter_dx_role_ad")
        )

    def test_view_encounter_does_not_overwrite_it(self):
        rec = self._reception(chief_complaint="Fever")
        rec.action_submit()
        encounter = rec.encounter_id
        encounter.chief_complaint = "Fever and cough"

        action = rec.action_submit()
        self.assertEqual(action["res_id"], encounter.id)
        self.assertEqual(rec.action_view_encounter()["res_id"], encounter.id)
        self.assertEqual(encounter.chief_complaint, "Fever and cough")
        self.assertEqual(len(rec.patient_id.encounter_ids), 1)

    def test_reception_user_submits_and_views(self):
        rec = (
            self.env["ni.reception"]
            .with_user(self.reception_user)
            .create({"name": "Walk-in", "class_id": self.enc_class.id})
        )
        rec.action_submit()
        self.assertTrue(rec.encounter_id)
        self.assertEqual(rec.action_submit()["res_id"], rec.encounter_id.id)

    def test_title_sets_gender_and_goes_to_the_patient(self):
        title = self.env["res.partner.title"].create(
            {"name": "Ms.", "gender": "female"}
        )
        form = Form(self.env["ni.reception"])
        form.name = "Titled Patient"
        form.class_id = self.enc_class
        form.title_id = title
        self.assertEqual(form.gender, "female")
        rec = form.save()
        rec.action_submit()
        self.assertEqual(rec.patient_id.title_id, title)
        self.assertEqual(rec.patient_id.gender, "female")
