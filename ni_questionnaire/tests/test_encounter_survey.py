#  Copyright (c) 2026 NSTDA
"""Start the encounter's questionnaire as the clinician who fills it in."""

from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestEncounterSurvey(HttpCase):
    def setUp(self):
        super().setUp()
        self.survey = self.env["survey.survey"].create(
            {
                "title": "Encounter Questionnaire",
                "subject_type": "ni.encounter",
                "question_and_page_ids": [(0, 0, {"title": "Question"})],
            }
        )
        encounter_class = self.env["ni.encounter.class"].create(
            {"name": "Questionnaire Class", "survey_id": self.survey.id}
        )
        patient = self.env["ni.patient"].create({"name": "Encounter Survey Patient"})
        self.encounter = self.env["ni.encounter"].create(
            {"patient_id": patient.id, "class_id": encounter_class.id}
        )
        self.clinician = new_test_user(
            self.env,
            login="encounter_survey_clinician",
            groups="ni_patient.group_user",
        )

    def test_clinician_can_open_a_survey_created_by_someone_else(self):
        self.assertNotEqual(self.survey.create_uid, self.clinician)
        encounter = self.encounter.with_user(self.clinician)

        action = encounter.action_start_survey()

        response = encounter.sudo().response_id
        self.assertEqual(response.encounter_id, self.encounter)
        self.assertEqual(response.patient_id, self.encounter.patient_id)
        self.assertEqual(response.partner_id, self.clinician.partner_id)
        self.authenticate(self.clinician.login, self.clinician.login)
        self.url_open(action["url"])
        # Core sets this cookie only when it lets the session in on the response.
        cookie = self.opener.cookies.get(f"survey_{self.survey.access_token}")
        self.assertEqual(cookie, response.access_token)

    def test_print_uses_the_started_response(self):
        encounter = self.encounter.with_user(self.clinician)
        encounter.action_start_survey()

        action = encounter.action_print_survey()

        token = encounter.sudo().response_id.access_token
        self.assertIn(f"answer_token={token}", action["url"])
        self.assertEqual(action["target"], "new")

    def test_completed_response_becomes_the_latest(self):
        encounter = self.encounter.with_user(self.clinician)
        encounter.action_start_survey()
        response = encounter.sudo().response_id
        self.assertFalse(self.encounter.response_latest_id)

        response._mark_done()
        self.env.flush_all()
        self.env.invalidate_all()

        self.assertEqual(self.encounter.response_latest_id.id, response.id)
