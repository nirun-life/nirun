#  Copyright (c) 2026 NSTDA

from datetime import datetime, timedelta

from odoo.tests import new_test_user


def create_appointment_data(cls):
    """Patient with a portal user, a performer and another patient."""
    env = cls.env
    cls.portal_user = new_test_user(
        env, login="ni_appointment_portal", groups="base.group_portal"
    )
    cls.patient = env["ni.patient"].create(
        {"partner_id": cls.portal_user.partner_id.id}
    )
    cls.other_patient = env["ni.patient"].create(
        {"partner_id": env["res.partner"].create({"name": "Other Patient"}).id}
    )
    cls.performer_user = new_test_user(
        env, login="ni_appointment_doctor", groups="base.group_user"
    )
    cls.performer = env["hr.employee"].create(
        {"name": "Dr. Appointment", "user_id": cls.performer_user.id}
    )
    cls.start = datetime.now().replace(microsecond=0) + timedelta(days=3)

    def appointment(patient, **vals):
        values = {
            "name": "Check-up",
            "patient_id": patient.id,
            "performer_id": cls.performer.id,
            "start": cls.start,
            "stop": cls.start + timedelta(minutes=30),
            "partner_ids": [(6, 0, [])],
        }
        values.update(vals)
        return env["ni.appointment"].create(values)

    cls._appointment = staticmethod(appointment)
