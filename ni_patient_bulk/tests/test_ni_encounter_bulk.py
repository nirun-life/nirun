#  Copyright (c) 2026 NSTDA
from odoo import fields
from odoo.tests import HttpCase, common, tagged

WAIT_FOR = """
const deadline = Date.now() + 20000;
const check = () => {
    if (document.querySelector("SELECTOR")) {
        console.log("test successful");
    } else if (Date.now() > deadline) {
        console.error("button not found");
    } else {
        setTimeout(check, 200);
    }
};
check();
"""


class TestNiEncounterBulk(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.enc_class = cls.env["ni.encounter.class"].search([], limit=1)
        cls.calendar = cls.env.company.resource_calendar_id
        cls.patients = cls.env["ni.patient"].create(
            [{"name": f"Bulk Patient {i}"} for i in range(3)]
        )

    def _wizard(self, **vals):
        return self.env["ni.encounter.bulk"].create(
            dict(
                {
                    "class_id": self.enc_class.id,
                    "calendar_id": self.calendar.id,
                    "period_start": fields.Datetime.now(),
                },
                **vals,
            )
        )

    def test_create_one_encounter_per_patient(self):
        wizard = self._wizard(patient_ids=[(6, 0, self.patients.ids)])
        action = wizard.action_create()

        encounters = self.env["ni.encounter"].search(
            [("patient_id", "in", self.patients.ids)]
        )
        self.assertEqual(len(encounters), 3)
        self.assertEqual(encounters.patient_id, self.patients)
        self.assertEqual(set(encounters.mapped("class_id")), {self.enc_class})
        self.assertEqual(set(encounters.mapped("state")), {"in-progress"})
        self.assertEqual(action["res_model"], "ni.encounter")
        self.assertIn(
            ("period_start_date", "=", wizard.period_start.date()), action["domain"]
        )

    def test_draft_keeps_encounters_draft(self):
        self._wizard(
            patient_ids=[(6, 0, self.patients[:1].ids)], state="draft"
        ).action_create()
        encounter = self.env["ni.encounter"].search(
            [("patient_id", "=", self.patients[0].id)]
        )
        self.assertEqual(encounter.state, "draft")

    def test_patients_already_in_service_today(self):
        self._wizard(patient_ids=[(6, 0, self.patients[:2].ids)]).action_create()
        wizard = self._wizard()
        self.assertEqual(wizard.encounter_patient_ids, self.patients[:2])
        self.assertEqual(wizard.encounter_patient_count, 2)

    def test_no_start_time(self):
        wizard = self.env["ni.encounter.bulk"].new({"period_start": False})
        self.assertFalse(wizard.encounter_patient_ids)
        self.assertEqual(wizard.encounter_patient_count, 0)


@tagged("post_install", "-at_install")
class TestNiEncounterBulkUi(HttpCase):
    def _check_button(self, view_type):
        self.browser_js(
            f"/web#action=ni_patient.ni_encounter_action&view_type={view_type}",
            WAIT_FOR.replace("SELECTOR", ".o_ni_patient_bulk_button"),
            login="admin",
        )

    def test_bulk_button_on_encounter_list(self):
        self._check_button("list")

    def test_bulk_button_on_encounter_kanban(self):
        self._check_button("kanban")
