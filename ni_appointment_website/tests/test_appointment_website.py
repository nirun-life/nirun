#  Copyright (c) 2026 NSTDA

import json
from datetime import date, timedelta

from odoo import http
from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestAppointmentWebsite(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.partner_id.write({"phone": "021111111", "mobile": "0812222222"})
        cls.user = new_test_user(
            cls.env, login="ni_appointment_booker", groups="base.group_portal"
        )
        cls.user.partner_id.write({"name": "Booker Self", "mobile": "0810000001"})
        cls.performer = cls.env["hr.employee"].create(
            {"name": "Dr. Website", "company_id": cls.company.id}
        )
        cls.day = (date.today() + timedelta(days=7)).isoformat()

    def _submit(self, **values):
        data = {
            "company_id": self.company.id,
            "patient_name": "Booker Self",
            "patient_mobile": "0810000001",
            "practitioner_id": self.performer.id,
            "start": self.day,
            "start_time": "09:00",
            "description": "Fever",
            "csrf_token": http.Request.csrf_token(self),
        }
        data.update(values)
        return self.url_open("/appointment/submit", data=data)

    def _appointments(self):
        return self.env["ni.appointment"].search(
            [("performer_id", "=", self.performer.id)]
        )

    def test_form_page(self):
        self.authenticate(self.user.login, self.user.login)
        response = self.url_open(f"/appointment/form?company_id={self.company.id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Dr. Website", response.text)
        self.assertIn("0812222222", response.text)

    def test_submit_for_yourself(self):
        self.authenticate(self.user.login, self.user.login)
        response = self._submit()
        self.assertEqual(response.status_code, 200)
        appointment = self._appointments()
        self.assertEqual(len(appointment), 1)
        self.assertEqual(appointment.patient_id.partner_id, self.user.partner_id)
        self.assertEqual(appointment.state, "draft")
        self.assertIn(self.user.partner_id, appointment.partner_ids)
        self.assertIn(f"/my/appointment/{appointment.id}", response.url)
        # a second booking finds the same patient
        self._submit(start_time="10:00")
        self.assertEqual(len(self._appointments().patient_id), 1)

    def test_submit_for_someone_else_finds_the_patient_by_phone(self):
        patient = self.env["ni.patient"].create(
            {
                "partner_id": self.env["res.partner"]
                .create({"name": "Cared Person", "mobile": "0890000002"})
                .id,
                "company_id": self.company.id,
            }
        )
        self.authenticate(self.user.login, self.user.login)
        self._submit(patient_name="Cared Person", patient_mobile="0890000002")
        self.assertEqual(self._appointments().patient_id, patient)
        # a new name and number registers a new patient
        self._submit(
            patient_name="New Person", patient_mobile="0890000003", start_time="11:00"
        )
        new = self._appointments().patient_id - patient
        self.assertEqual(new.name, "New Person")

    def test_check_counts_the_slot(self):
        self.authenticate(self.user.login, self.user.login)
        self._submit()
        self.authenticate(None, None)
        response = self.url_open(
            f"/appointment/check?performer_id={self.performer.id}"
            f"&start_date={self.day}&start_time=09:15"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.text), {"count": 1})
        response = self.url_open(
            f"/appointment/check?performer_id={self.performer.id}"
            f"&start_date={self.day}&start_time=13:00"
        )
        self.assertEqual(json.loads(response.text), {"count": 0})
