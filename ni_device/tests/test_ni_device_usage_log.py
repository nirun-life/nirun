from odoo import fields

from .common import TestDeviceCommon


class TestDeviceUsageLog(TestDeviceCommon):
    """An observation sheet taken with a device leaves a usage log."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.patient = cls.env["ni.patient"].create({"name": "Usage Patient"})
        cls.other_device = cls.env["ni.device"].create(
            {
                "name": "BP Monitor #2",
                "definition_id": cls.definition.id,
                "serial_number": "SN-002",
                "received_date": fields.Date.today(),
            }
        )

    def _logs(self, sheet):
        return self.env["ni.device.usage"].search(
            [("res_model", "=", sheet._name), ("res_id", "=", sheet.id)]
        )

    def test_sheet_with_device_creates_usage_log(self):
        sheet = self.env["ni.observation.sheet"].create(
            {"patient_id": self.patient.id, "device_id": self.device.id}
        )
        log = self._logs(sheet)
        self.assertEqual(len(log), 1)
        self.assertEqual(log.device_id, self.device)
        self.assertEqual(log.patient_id, self.patient)

    def test_batch_create_logs_each_sheet(self):
        sheets = self.env["ni.observation.sheet"].create(
            [
                {"patient_id": self.patient.id, "device_id": self.device.id},
                {"patient_id": self.patient.id, "device_id": self.other_device.id},
            ]
        )
        self.assertEqual(self._logs(sheets[0]).device_id, self.device)
        self.assertEqual(self._logs(sheets[1]).device_id, self.other_device)

    def test_sheet_without_device_has_no_log(self):
        sheet = self.env["ni.observation.sheet"].create({"patient_id": self.patient.id})
        self.assertFalse(self._logs(sheet))

    def test_changing_device_replaces_log(self):
        sheet = self.env["ni.observation.sheet"].create(
            {"patient_id": self.patient.id, "device_id": self.device.id}
        )
        sheet.device_id = self.other_device
        log = self._logs(sheet)
        self.assertEqual(len(log), 1)
        self.assertEqual(log.device_id, self.other_device)
