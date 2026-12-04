#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestCalendarCopy(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.calendar = cls.env["resource.calendar"].create(
            {
                "name": "Copy Calendar",
                "attendance_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Monday Morning",
                            "dayofweek": "0",
                            "hour_from": 8,
                            "hour_to": 12,
                            "day_period": "morning",
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "name": "Late shift",
                            "dayofweek": "0",
                            "hour_from": 13,
                            "hour_to": 17,
                            "day_period": "afternoon",
                        },
                    ),
                ],
            }
        )

    def test_wizard_copies_to_another_day(self):
        action = self.calendar.action_copy_wizard()
        wizard = (
            self.env[action["res_model"]]
            .with_context(**action["context"])
            .create(
                {
                    "attendance_ids": [(6, 0, self.calendar.attendance_ids.ids)],
                    "dayofweek": "5",
                }
            )
        )
        self.assertEqual(wizard.calendar_id, self.calendar)
        wizard.action_copy()
        saturday = self.calendar.attendance_ids.filtered(
            lambda a: a.dayofweek == "5"
        ).sorted("hour_from")
        self.assertEqual(
            saturday.mapped("name"), ["Saturday Morning", "Late shift (Saturday)"]
        )
        self.assertEqual(saturday.mapped("hour_from"), [8, 13])
        self.assertEqual(saturday.mapped("hour_to"), [12, 17])

    def test_day_labels(self):
        labels = self.env["resource.calendar.attendance"].get_all_dayofweek_label()
        self.assertEqual(labels[0], "Monday")
        self.assertEqual(len(labels), 7)
