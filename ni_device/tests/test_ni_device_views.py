from odoo.tests import common, new_test_user


class TestDeviceFormGroups(common.TransactionCase):
    """The template warning on the device form is shown to patient admins."""

    WARNING = "Changing the template will overwrite"

    def _form_arch(self, user):
        view = self.env.ref("ni_device.ni_device_view_form")
        return self.env["ni.device"].with_user(user).get_view(view.id, "form")["arch"]

    def test_admin_sees_template_warning(self):
        user = new_test_user(
            self.env,
            login="ni_device_admin",
            groups="base.group_user,ni_patient.group_admin",
        )
        self.assertIn(self.WARNING, self._form_arch(user))

    def test_user_does_not_see_template_warning(self):
        user = new_test_user(
            self.env,
            login="ni_device_user",
            groups="base.group_user,ni_patient.group_user",
        )
        self.assertNotIn(self.WARNING, self._form_arch(user))
