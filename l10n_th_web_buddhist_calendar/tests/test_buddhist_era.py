#  Copyright (c) 2026 NSTDA

from datetime import date, datetime

from odoo.tests import TransactionCase, tagged

from ..models.buddhist_era import to_buddhist_years


@tagged("post_install", "-at_install")
class TestBuddhistEra(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("th_TH")
        # 29 Feb of a leap year: its B.E. year (2503) is not a leap year
        cls.rate = cls.env["res.currency.rate"].create(
            {
                "name": "1960-02-29",
                "rate": 1.5,
                "currency_id": cls.env.ref("base.EUR").id,
            }
        )
        cls.th_env = cls.env(
            context=dict(cls.env.context, lang="th_TH", tz="Asia/Bangkok")
        )
        cls.en_env = cls.env(
            context=dict(cls.env.context, lang="en_US", tz="Asia/Bangkok")
        )

    def test_to_buddhist_years(self):
        self.assertEqual(to_buddhist_years("29/02/1960"), "29/02/2503")
        self.assertEqual(to_buddhist_years("W1 2025"), "W1 2568")
        self.assertEqual(to_buddhist_years("10:00 29 Feb"), "10:00 29 Feb")
        self.assertEqual(to_buddhist_years(False), False)

    def test_qweb_date(self):
        value = date(1960, 2, 29)
        converter = "ir.qweb.field.date"
        self.assertEqual(self.th_env[converter].value_to_html(value, {}), "29/02/2503")
        self.assertEqual(self.en_env[converter].value_to_html(value, {}), "02/29/1960")

    def test_qweb_datetime(self):
        # 31 Dec 2025 20:00 UTC is already 2026 (B.E. 2569) in Bangkok
        value = datetime(2025, 12, 31, 20, 0)
        converter = "ir.qweb.field.datetime"
        self.assertEqual(
            self.th_env[converter].value_to_html(value, {}), "01/01/2569 03:00:00"
        )
        # en_US prints the time with AM/PM on 19.0
        self.assertTrue(
            self.en_env[converter]
            .value_to_html(value, {})
            .startswith("01/01/2026 03:00:00")
        )

    def test_mail_render(self):
        templates = {
            "inline_template": "{{ format_date(object.name) }}"
            " | {{ format_date(object.name, lang_code='en_US') }}",
            "qweb": '<p><t t-out="format_date(object.name)"/></p>',
        }
        expected = {
            "inline_template": "29/02/2503 | 02/29/1960",
            "qweb": "<p>29/02/2503</p>",
        }
        for engine, template in templates.items():
            with self.subTest(engine=engine):
                result = self.th_env["mail.render.mixin"]._render_template(
                    template, self.rate._name, self.rate.ids, engine=engine
                )
                self.assertEqual(str(result[self.rate.id]), expected[engine])
        result = self.en_env["mail.render.mixin"]._render_template(
            templates["inline_template"], self.rate._name, self.rate.ids
        )
        self.assertEqual(result[self.rate.id], "02/29/1960 | 02/29/1960")

    def test_read_group_labels(self):
        domain = [("id", "=", self.rate.id)]
        Rate = self.th_env["res.currency.rate"]
        [group] = Rate.formatted_read_group(domain, ["name:year"], ["rate:sum"])
        self.assertEqual(group["name:year"], ("1960-01-01", "2503"))
        [group] = Rate.formatted_read_group(domain, ["name:day"], ["rate:sum"])
        self.assertEqual(group["name:day"][0], "1960-02-29")
        self.assertIn("2503", group["name:day"][1])
        self.assertIn("29", group["name:day"][1])
        [group] = Rate.formatted_read_group(domain, ["name:year_number"], ["rate:sum"])
        self.assertEqual(group["name:year_number"], 1960)
        [group] = self.en_env["res.currency.rate"].formatted_read_group(
            domain, ["name:year"], ["rate:sum"]
        )
        self.assertEqual(group["name:year"], ("1960-01-01", "1960"))

    def test_stored_dates_unchanged(self):
        self.assertEqual(
            self.th_env["res.currency.rate"]
            .browse(self.rate.id)
            .read(["name"])[0]["name"],
            date(1960, 2, 29),
        )
