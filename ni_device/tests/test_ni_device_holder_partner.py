from .common import TestDeviceCommon


class TestDeviceHolderPartner(TestDeviceCommon):
    """The holder partner comes from the employee's user, else its work contact."""

    def test_employee_without_user_uses_work_contact(self):
        self.assertFalse(self.employee.user_id)
        self.assertTrue(self.employee.work_contact_id)
        holder = self.env["ni.device.holder"].new(
            {"holder_employee_id": self.employee.id}
        )
        holder._onchange_holder_employee()
        self.assertEqual(holder.holder_partner_id, self.employee.work_contact_id)

    def test_employee_with_user_uses_user_partner(self):
        user = self.env["res.users"].create(
            {"name": "Holder User", "login": "ni_device_holder_user"}
        )
        self.employee.user_id = user
        holder = self.env["ni.device.holder"].new(
            {"holder_employee_id": self.employee.id}
        )
        holder._onchange_holder_employee()
        self.assertEqual(holder.holder_partner_id, user.partner_id)

    def test_new_holder_without_user_uses_work_contact(self):
        request = self.env["ni.device.request"].new(
            {
                "device_id": self.device.id,
                "request_type": "request_transfer",
                "new_holder_employee_id": self.employee.id,
            }
        )
        request._onchange_new_holder_employee()
        self.assertEqual(request.new_holder_partner_id, self.employee.work_contact_id)

    def test_request_wizard_defaults_to_work_contact(self):
        self.device.holder_employee_id = self.employee
        action = self.device.action_request_return()
        self.assertEqual(
            action["context"]["default_holder_partner_id"],
            self.employee.work_contact_id.id,
        )
