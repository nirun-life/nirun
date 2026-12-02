#  Copyright (c) 2026 NSTDA

import json
from datetime import date, timedelta

from odoo import fields, http
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger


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

    def _cared_patient(self, name="Cared Person", mobile="0890000002"):
        partner = self.env["res.partner"].create({"name": name, "mobile": mobile})
        return self.env["ni.patient"].create(
            {"partner_id": partner.id, "company_id": self.company.id}
        )

    def _relate(self, patient, **values):
        return self.env["ni.patient.related.person"].create(
            {
                "partner_id": self.user.partner_id.id,
                "patient_id": patient.id,
                "relationship_ids": [
                    (6, 0, self.env.ref("ni_related_person.REL_CHILD").ids)
                ],
                **values,
            }
        )

    def _assert_not_linked(self, response, patient):
        self.assertIn("record you as a related person", response.text)
        self.assertFalse(self._appointments())
        self.assertFalse(
            self.env["ni.appointment"].search([("patient_id", "=", patient.id)])
        )

    def _submit_for_cared_patient(self, **relation):
        patient = self._cared_patient()
        self._relate(patient, **relation)
        self.authenticate(self.user.login, self.user.login)
        response = self._submit(
            patient_name="Cared Person", patient_mobile="0890000002"
        )
        return patient, response

    def _assert_linked(self, patient):
        appointment = self._appointments()
        self.assertEqual(len(appointment), 1)
        self.assertEqual(appointment.patient_id, patient)

    def test_submit_with_any_relationship_type(self):
        # an emergency contact may book as well: only the period matters
        patient, _response = self._submit_for_cared_patient(
            relationship_ids=[(6, 0, self.env.ref("ni_related_person.REL_C").ids)]
        )
        self._assert_linked(patient)

    def test_submit_with_a_current_relationship_until_later_today(self):
        now = fields.Datetime.now()
        patient, _response = self._submit_for_cared_patient(
            period_start=now - timedelta(days=30),
            period_end=now + timedelta(minutes=1),
        )
        self._assert_linked(patient)

    def test_submit_with_an_expired_relationship(self):
        patient, response = self._submit_for_cared_patient(
            period_start="2020-01-01 00:00:00",
            period_end="2021-01-01 00:00:00",
        )
        self._assert_not_linked(response, patient)

    def test_submit_with_a_future_relationship(self):
        now = fields.Datetime.now()
        patient, response = self._submit_for_cared_patient(
            period_start=now + timedelta(days=3)
        )
        self._assert_not_linked(response, patient)

    def test_submit_with_a_relationship_starting_later_today(self):
        # Date / Time mode: the same calendar day is not enough
        patient, response = self._submit_for_cared_patient(
            period_mode="datetime",
            period_start=fields.Datetime.now() + timedelta(minutes=1),
        )
        self._assert_not_linked(response, patient)

    def test_submit_with_a_relationship_ended_earlier_today(self):
        now = fields.Datetime.now()
        patient, response = self._submit_for_cared_patient(
            period_mode="datetime",
            period_start=now - timedelta(days=30),
            period_end=now - timedelta(minutes=1),
        )
        self._assert_not_linked(response, patient)

    def test_submit_with_a_date_relationship_for_today_only(self):
        # Date mode: both ends are whole days, included
        today = fields.Date.context_today(self.user.with_user(self.user))
        patient, _response = self._submit_for_cared_patient(
            period_mode="date",
            period_start_date=today,
            period_end_date=today,
        )
        self._assert_linked(patient)

    def test_submit_with_an_expired_date_relationship(self):
        today = fields.Date.context_today(self.user.with_user(self.user))
        patient, response = self._submit_for_cared_patient(
            period_mode="date",
            period_start_date=today - timedelta(days=30),
            period_end_date=today - timedelta(days=1),
        )
        self._assert_not_linked(response, patient)

    def test_submit_for_a_related_patient(self):
        patient = self._cared_patient()
        self._relate(patient)
        self.authenticate(self.user.login, self.user.login)
        self._submit(patient_name="Cared Person", patient_mobile="0890000002")
        self.assertEqual(self._appointments().patient_id, patient)

    def test_submit_for_an_unrelated_patient_links_nothing(self):
        patient = self._cared_patient()
        patients = self.env["ni.patient"].search_count([])
        self.authenticate(self.user.login, self.user.login)
        response = self._submit(
            patient_name="Cared Person", patient_mobile="0890000002"
        )
        self.assertIn("record you as a related person", response.text)
        self.assertFalse(self._appointments())
        self.assertFalse(
            self.env["ni.appointment"].search([("patient_id", "=", patient.id)])
        )
        self.assertEqual(self.env["ni.patient"].search_count([]), patients)

    def test_submit_with_several_matches_links_nothing(self):
        first = self._cared_patient()
        second = self._cared_patient(mobile="0890000009")
        self._relate(first)
        self._relate(second)
        self.authenticate(self.user.login, self.user.login)
        response = self._submit(patient_name="Cared Person", patient_mobile="")
        self.assertIn("record you as a related person", response.text)
        self.assertFalse(self._appointments())

    def test_submit_for_an_existing_contact_links_nothing(self):
        contact = self.env["res.partner"].create(
            {"name": "Known Contact", "mobile": "0890000004"}
        )
        self.authenticate(self.user.login, self.user.login)
        self._submit(patient_name="Known Contact", patient_mobile="0890000004")
        self.assertFalse(self._appointments())
        self.assertFalse(contact.patient_ids)

    def test_submit_for_a_new_person_registers_them(self):
        self.authenticate(self.user.login, self.user.login)
        self._submit(patient_name="New Person", patient_mobile="0890000003")
        patient = self._appointments().patient_id
        self.assertEqual(patient.name, "New Person")
        self.assertEqual(patient.mobile, "0890000003")

    def test_submit_only_by_post_with_csrf(self):
        self.authenticate(self.user.login, self.user.login)
        query = (
            f"/appointment/submit?company_id={self.company.id}"
            f"&patient_name=Booker%20Self&practitioner_id={self.performer.id}"
            f"&start={self.day}&start_time=09:00"
            f"&csrf_token={http.Request.csrf_token(self)}"
        )
        self.assertEqual(self.url_open(query).status_code, 405)
        self.assertEqual(self.url_open(query, method="HEAD").status_code, 405)
        with mute_logger("odoo.http"):
            response = self._submit(csrf_token="")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self._appointments())
        self.assertFalse(self.user.partner_id.patient_ids)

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
