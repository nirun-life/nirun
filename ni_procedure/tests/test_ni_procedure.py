#  Copyright (c) 2026 NSTDA

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user


class TestProcedure(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.patient = cls.env["ni.patient"].create(
            {"partner_id": cls.env["res.partner"].create({"name": "Procedure P."}).id}
        )
        cls.employee = cls.env["hr.employee"].create({"name": "Test Performer"})
        cls.code = cls.env["ni.procedure.code"].create(
            {"name": "Test Dressing", "code": "TDR", "duration_hours": 0.5}
        )

    def _create_procedure(self, **kwargs):
        return self.env["ni.procedure"].create(
            {
                "patient_id": self.patient.id,
                "code_id": self.code.id,
                "performer_ref": f"hr.employee,{self.employee.id}",
                **kwargs,
            }
        )

    def test_summary_with_note(self):
        procedure = self._create_procedure(note="Left arm")
        self.assertEqual(procedure.event_id.summary, "Test Dressing; Left arm")
        procedure.note = False
        self.assertEqual(procedure.event_id.summary, "Test Dressing")

    def test_name_with_state(self):
        procedure = self._create_procedure(state="completed")
        self.assertEqual(
            procedure.with_context(show_state=True).name_get(),
            [(procedure.id, "Test Dressing (Completed)")],
        )

    def test_employee_default_and_write(self):
        procedure = (
            self.env["ni.procedure"]
            .with_context(default_performer_ref=f"hr.employee,{self.employee.id}")
            .create({"patient_id": self.patient.id, "code_id": self.code.id})
        )
        self.assertEqual(procedure.performer_ref, self.employee)
        other = self.env["hr.employee"].create({"name": "Other employee"})
        procedure.performer_ref = f"hr.employee,{other.id}"
        self.assertEqual(procedure.performer_ref, other)

    def test_self_performed_overrides_default_and_preserves_patient(self):
        procedure = (
            self.env["ni.procedure"]
            .with_context(default_performer_ref=f"hr.employee,{self.employee.id}")
            .create(
                {
                    "patient_id": self.patient.id,
                    "code_id": self.code.id,
                    "performer_ref": f"ni.patient,{self.patient.id}",
                }
            )
        )
        self.assertEqual(procedure.performer_ref, self.patient)
        with Form(procedure) as form:
            form.note = "Independent exercise"
        self.assertEqual(procedure.performer_ref, self.patient)
        procedure.performer_ref = f"hr.employee,{self.employee.id}"
        self.assertEqual(procedure.performer_ref, self.employee)

    def test_rejects_other_patient_and_reassignment(self):
        other = self.env["ni.patient"].create({"name": "Other patient"})
        procedure = self._create_procedure()
        with self.assertRaises(ValidationError):
            procedure.write({"performer_ref": f"ni.patient,{other.id}"})
        procedure.write({"performer_ref": f"ni.patient,{self.patient.id}"})
        with self.assertRaises(ValidationError):
            procedure.write({"patient_id": other.id})

    def test_rejects_other_patient_on_create(self):
        other = self.env["ni.patient"].create({"name": "Another patient"})
        with self.assertRaises(ValidationError):
            self._create_procedure(performer_ref=f"ni.patient,{other.id}")

    def test_requires_employee_without_self_reference(self):
        with self.assertRaises(ValidationError):
            self._create_procedure(performer_ref=False)

    def test_viewer_cannot_change_performer(self):
        viewer = new_test_user(
            self.env, login="procedure_reader", groups="ni_procedure.group_viewer"
        )
        with self.assertRaises(AccessError):
            self._create_procedure().with_user(viewer).write(
                {"performer_ref": f"ni.patient,{self.patient.id}"}
            )

    def test_cannot_delete_performing_employee(self):
        self._create_procedure()
        with self.assertRaises(UserError):
            self.employee.unlink()

    def test_default_is_current_employee(self):
        user = new_test_user(
            self.env,
            login="procedure_staff",
            groups="ni_procedure.group_user,ni_patient.group_user",
        )
        self.employee.user_id = user
        procedure = (
            self.env["ni.procedure"]
            .with_user(user)
            .create({"patient_id": self.patient.id, "code_id": self.code.id})
        )
        self.assertEqual(procedure.performer_ref, self.employee)

    def test_rejects_unsupported_model(self):
        with self.assertRaises(ValidationError):
            self._create_procedure(
                performer_ref=f"res.partner,{self.patient.partner_id.id}"
            )

    def test_rejects_recordset_in_create_values(self):
        with self.assertRaises(ValidationError):
            self._create_procedure(performer_ref=self.employee)

    def test_rejects_missing_employee_reference(self):
        with self.assertRaises(ValidationError):
            self._create_procedure(performer_ref="hr.employee,2147483647")

    def test_rejects_missing_employee_reference_on_write(self):
        procedure = self._create_procedure()
        with self.assertRaises(ValidationError):
            procedure.write({"performer_ref": "hr.employee,2147483647"})

    def test_cannot_clear_employee(self):
        procedure = self._create_procedure()
        with self.assertRaises(ValidationError):
            procedure.write({"performer_ref": False})

    def test_user_without_employee_must_supply_performer(self):
        user = new_test_user(
            self.env,
            login="procedure_writer",
            groups="ni_procedure.group_user,ni_patient.group_user",
        )
        self.assertFalse(user.employee_id)
        procedures = self.env["ni.procedure"].with_user(user)
        values = {"patient_id": self.patient.id, "code_id": self.code.id}
        with self.assertRaises(ValidationError):
            procedures.create(values)
        procedure = procedures.create(
            dict(values, performer_ref=f"ni.patient,{self.patient.id}")
        )
        self.assertEqual(procedure.performer_ref, self.patient)

    def test_mixed_batch_keeps_individual_performers(self):
        values = {"patient_id": self.patient.id, "code_id": self.code.id}
        employee, patient = self.env["ni.procedure"].create(
            [
                dict(values, performer_ref=f"hr.employee,{self.employee.id}"),
                dict(values, performer_ref=f"ni.patient,{self.patient.id}"),
            ]
        )
        self.assertEqual(employee.performer_ref, self.employee)
        self.assertEqual(patient.performer_ref, self.patient)
        for procedure in (employee, patient):
            performer = procedure.performer_ref
            self.assertEqual(
                self.env["ni.procedure"].search(
                    [
                        ("id", "in", (employee | patient).ids),
                        ("performer_ref", "=", f"{performer._name},{performer.id}"),
                    ]
                ),
                procedure,
            )
