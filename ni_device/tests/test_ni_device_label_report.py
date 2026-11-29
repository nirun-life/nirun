from .common import TestDeviceCommon


class TestDeviceLabelReport(TestDeviceCommon):
    def test_label_report_renders(self):
        html, report_type = self.env["ir.actions.report"]._render_qweb_html(
            "ni_device.action_report_device_label", self.device.ids
        )
        self.assertEqual(report_type, "html")
        html = html.decode()
        self.assertIn(self.device.name, html)
        self.assertIn(self.device.serial_number, html)

    def test_label_layout_print_action(self):
        # without a document layout the action opens the layout configurator
        self.env.company.external_report_layout_id = self.env.ref(
            "web.external_layout_standard"
        )
        layout = self.env["ni.device.label.layout"].create(
            {"device_id": self.device.id, "quantity": 2}
        )
        action = layout.action_print()
        self.assertEqual(action["report_name"], "ni_device.report_device_label")
        self.assertEqual(action["data"]["quantity"], 2)
