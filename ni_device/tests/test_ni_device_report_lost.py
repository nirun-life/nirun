from .common import TestDeviceCommon


class TestDeviceReportLostMessage(TestDeviceCommon):
    def _report(self, action_type, note=False):
        wizard = self.env["ni.device.report.lost.wizard"].create(
            {"device_id": self.device.id, "action_type": action_type, "note": note}
        )
        wizard.action_confirm()
        return self.device.message_ids[0].body

    def test_lost_message_is_formatted(self):
        body = self._report("lost")
        self.assertIn("<b>", body)
        self.assertNotIn("&lt;b&gt;", body)

    def test_note_is_escaped(self):
        self.device.availability_status = "lost"
        body = self._report("found", note="<script>alert(1)</script>")
        self.assertIn("&lt;script&gt;", body)
        self.assertNotIn("<script>", body)
