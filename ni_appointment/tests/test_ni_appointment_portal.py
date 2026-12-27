#  Copyright (c) 2026 NSTDA

from odoo import http
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger

from .common import create_appointment_data


@tagged("post_install", "-at_install")
class TestAppointmentPortal(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        create_appointment_data(cls)
        cls.mine = cls._appointment(cls.patient, name="My Check-up")
        cls.mine.action_active()
        cls.other = cls._appointment(cls.other_patient, name="Other Check-up")
        cls.other.action_active()

    def setUp(self):
        super().setUp()
        self.authenticate(self.portal_user.login, self.portal_user.login)

    def test_list_shows_own_appointments(self):
        response = self.url_open("/my/appointment")
        self.assertEqual(response.status_code, 200)
        self.assertIn("My Check-up", response.text)
        self.assertNotIn("Other Check-up", response.text)
        home = self.url_open("/my/home")
        self.assertEqual(home.status_code, 200)

    def test_detail_of_own_appointment(self):
        response = self.url_open(f"/my/appointment/{self.mine.id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Dr. Appointment", response.text)

    def test_no_detail_of_another_patient(self):
        response = self.url_open(f"/my/appointment/{self.other.id}")
        self.assertNotIn("Other Check-up", response.text)

    def _cancel(self, appointment, **data):
        reason = self.env["ni.appointment.cancel.reason"].search([], limit=1)
        return self.url_open(
            "/appointment/cancel",
            data={
                "appointment_id": appointment.id,
                "reason_id": reason.id,
                "reason_detail": "Cannot come",
                "csrf_token": http.Request.csrf_token(self),
                **data,
            },
        )

    def _login_as(self, group):
        user = new_test_user(self.env, login="ni_appointment_staff", groups=group)
        self.authenticate(user.login, user.login)
        return user

    def test_cancel_own_appointment(self):
        self._cancel(self.mine)
        self.assertEqual(self.mine.state, "revoked")
        self.assertEqual(self.mine.cancel_note, "Cannot come")

    def test_cannot_cancel_another_patient_appointment(self):
        self._cancel(self.other)
        self.assertEqual(self.other.state, "active")

    def test_viewer_cancels_only_when_attending(self):
        viewer = self._login_as("ni_patient.group_viewer")
        self._cancel(self.other)
        self.assertEqual(self.other.state, "active")
        self.assertFalse(self.other.cancel_reason_id)
        self.other.partner_ids += viewer.partner_id
        self._cancel(self.other)
        self.assertEqual(self.other.state, "revoked")

    def test_user_with_write_access_can_cancel(self):
        self._login_as("ni_patient.group_user")
        self._cancel(self.other)
        self.assertEqual(self.other.state, "revoked")

    def test_cancel_with_invalid_values(self):
        for data in ({"appointment_id": "x"}, {"reason_id": "x"}, {"reason_id": ""}):
            with self.subTest(data=data):
                response = self._cancel(self.mine, **data)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.mine.state, "active")

    def test_cancel_only_by_post_with_csrf(self):
        reason = self.env["ni.appointment.cancel.reason"].search([], limit=1)
        query = (
            f"/appointment/cancel?appointment_id={self.mine.id}&reason_id={reason.id}"
            f"&csrf_token={http.Request.csrf_token(self)}"
        )
        self.assertEqual(self.url_open(query).status_code, 405)
        self.assertEqual(self.url_open(query, head=True).status_code, 405)
        with mute_logger("odoo.http"):
            response = self.url_open(
                "/appointment/cancel",
                data={"appointment_id": self.mine.id, "reason_id": reason.id},
            )
        self.assertEqual(response.status_code, 400)
        self.mine.invalidate_recordset()
        self.assertEqual(self.mine.state, "active")
        self.assertFalse(self.mine.cancel_reason_id)
