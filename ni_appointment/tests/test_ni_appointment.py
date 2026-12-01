#  Copyright (c) 2026 NSTDA

from odoo.exceptions import UserError
from odoo.tests import TransactionCase

from .common import create_appointment_data


class TestAppointment(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        create_appointment_data(cls)

    def test_display_name(self):
        appointment = self._appointment(self.patient)
        date = str(self.start.date())
        self.assertEqual(appointment.display_name, f"Check-up {date}")
        appointment.state = "completed"
        appointment.invalidate_recordset(["display_name"])
        self.assertEqual(appointment.display_name, f"Check-up {date}  ✅")
        appointment.state = "revoked"
        named = appointment.with_context(show_employee=True)
        named.invalidate_recordset(["display_name"])
        self.assertEqual(named.display_name, f"Check-up {date}  ❌\nDr. Appointment")

    def test_hide_next_in_batch(self):
        appointments = self._appointment(self.patient) | self._appointment(
            self.other_patient
        )
        self.assertEqual(appointments.mapped("hide_next"), [False, False])
        new = self.env["ni.appointment"].new({"name": "New"})
        self.assertFalse(new.hide_next)

    def test_active_adds_patient_and_performer(self):
        appointment = self._appointment(self.patient)
        appointment.action_active()
        self.assertEqual(appointment.state, "active")
        self.assertIn(self.patient.partner_id, appointment.partner_ids)
        self.assertIn(self.performer_user.partner_id, appointment.partner_ids)

    def test_cancel_wizard(self):
        appointment = self._appointment(self.patient)
        reason = self.env["ni.appointment.cancel.reason"].search([], limit=1)
        wizard = self.env["ni.appointment.cancel.wizard"].create(
            {
                "appointment_id": appointment.id,
                "cancel_reason_id": reason.id,
                "cancel_note": "Patient asked",
            }
        )
        wizard.action_cancel()
        self.assertEqual(appointment.state, "revoked")
        self.assertEqual(appointment.cancel_reason_id, reason)
        self.assertTrue(appointment.cancel_date)
        self.assertEqual(appointment.cancel_uid, self.env.user)

    def test_revoke(self):
        appointment = self._appointment(self.patient)
        appointment.action_active()
        appointment.action_revoked()
        self.assertEqual(appointment.state, "revoked")
        self.assertTrue(appointment.cancel_date)

    def test_unlink_removes_the_calendar_event(self):
        appointment = self._appointment(self.patient)
        event = appointment.event_id
        appointment.unlink()
        self.assertFalse(event.exists())

    def test_no_recursive_parent(self):
        first = self._appointment(self.patient)
        second = self._appointment(self.patient, parent_id=first.id)
        with self.assertRaises(UserError):
            first.parent_id = second

    def test_encounter_next_appointment(self):
        encounter = self.env["ni.encounter"].create(
            {
                "patient_id": self.patient.id,
                "class_id": self.env.ref("ni_patient.class_AMB").id,
            }
        )
        self.assertEqual(encounter.next_appointment_info, "Make")
        appointment = self._appointment(self.patient, encounter_id=encounter.id)
        self.assertEqual(encounter.next_appointment_id, appointment)
        self.assertEqual(encounter.next_appointment_info, str(self.start.date()))
        action = encounter.action_next_appointment()
        self.assertEqual(action["res_id"], appointment.id)
