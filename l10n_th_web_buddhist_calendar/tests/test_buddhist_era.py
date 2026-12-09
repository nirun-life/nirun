#  Copyright (c) 2026 NSTDA

from datetime import date, datetime

from odoo.tests import TransactionCase, tagged

from ..models.buddhist_era import to_buddhist_pattern, to_buddhist_week_label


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

    def test_to_buddhist_pattern(self):
        # Only the year fields change; quoted literals and other fields stay
        self.assertEqual(to_buddhist_pattern("dd/MM/yyyy", 1960), "dd/MM/2503")
        self.assertEqual(to_buddhist_pattern("dd/MM/yy", 2025), "dd/MM/68")
        self.assertEqual(to_buddhist_pattern("d MMM y", 1960), "d MMM 2503")
        self.assertEqual(
            to_buddhist_pattern("dd/MM/yyyy HH:mm Z", 2025), "dd/MM/2568 HH:mm Z"
        )
        self.assertEqual(
            to_buddhist_pattern("'W'w YYYY", 2025, week_year=2026), "'W'w 2569"
        )
        self.assertEqual(
            to_buddhist_pattern("'yyyy 2025' yyyy", 2025), "'yyyy 2025' 2568"
        )
        self.assertEqual(to_buddhist_pattern("d MMMM G y", 2025), "d MMMM พ.ศ. 2568")
        # A quoted literal next to the year keeps its quotes apart
        self.assertEqual(to_buddhist_pattern("'FY 'yyyy", 2025), "'FY '2568")
        self.assertEqual(to_buddhist_pattern("yyyy'-Q'", 2025), "2568'-Q'")
        self.assertEqual(to_buddhist_week_label("W1 2026"), "W1 2569")
        self.assertEqual(to_buddhist_week_label("1 2026"), "1 2026")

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
        self.assertEqual(
            self.en_env[converter].value_to_html(value, {}), "01/01/2026 03:00:00"
        )

    def test_qweb_patterns(self):
        # A time zone offset or another four-digit number is not a year
        value = datetime(2025, 6, 15, 3, 30)
        converter = "ir.qweb.field.datetime"
        options = {"format": "dd/MM/yyyy HH:mm Z", "tz_name": "Asia/Bangkok"}
        self.assertEqual(
            self.th_env[converter].value_to_html(value, options),
            "15/06/2568 10:30 +0700",
        )
        self.assertEqual(
            self.en_env[converter].value_to_html(value, options),
            "15/06/2025 10:30 +0700",
        )
        converter = "ir.qweb.field.date"
        for value, pattern, expected in (
            (date(2025, 6, 15), "dd/MM/yy", "15/06/68"),
            (date(1960, 2, 29), "dd/MM/yy", "29/02/03"),
            (date(1960, 2, 29), "d MMMM G y", "29 กุมภาพันธ์ พ.ศ. 2503"),
            # Quoted text right next to the year, or an apostrophe ('')
            (date(2025, 6, 15), "'FY 'yyyy", "FY 2568"),
            (date(2025, 6, 15), "yyyy'-Q'", "2568-Q"),
            (date(2025, 6, 15), "'FY 'yy''", "FY 68'"),
        ):
            with self.subTest(pattern=pattern, value=value):
                self.assertEqual(
                    self.th_env[converter].value_to_html(value, {"format": pattern}),
                    expected,
                )
        self.assertEqual(
            self.en_env[converter].value_to_html(
                date(2025, 6, 15), {"format": "dd/MM/yy"}
            ),
            "15/06/25",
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
        result = self.th_env["mail.render.mixin"]._render_template(
            "{{ format_date(object.name, 'dd/MM/yy') }}", self.rate._name, self.rate.ids
        )
        self.assertEqual(result[self.rate.id], "29/02/03")
        result = self.th_env["mail.render.mixin"]._render_template(
            "{{ format_date(object.name, \"'FY 'yyyy\") }}",
            self.rate._name,
            self.rate.ids,
        )
        self.assertEqual(result[self.rate.id], "FY 2503")

    def test_mail_format_datetime(self):
        # The template functions of mail.render.mixin, as a template calls them
        value = datetime(2025, 6, 15, 3, 30)
        pattern = "dd/MM/yyyy HH:mm Z"
        for env, expected in (
            (self.th_env, "15/06/2568 10:30 +0700"),
            (self.en_env, "15/06/2025 10:30 +0700"),
        ):
            format_datetime = env["mail.render.mixin"]._render_eval_context()[
                "format_datetime"
            ]
            self.assertEqual(
                format_datetime(value, tz="Asia/Bangkok", dt_format=pattern), expected
            )

    def test_read_group_labels(self):
        domain = [("id", "=", self.rate.id)]
        Rate = self.th_env["res.currency.rate"]
        [group] = Rate.read_group(domain, ["rate:sum"], ["name:year"])
        self.assertEqual(group["name:year"], "2503")
        self.assertEqual(group["__range"]["name:year"]["from"], "1960-01-01")
        [group] = Rate.read_group(domain, ["rate:sum"], ["name:week"])
        self.assertTrue(group["name:week"].endswith(" 2503"), group["name:week"])
        [group] = Rate.read_group(domain, ["rate:sum"], ["name:day"])
        self.assertIn("2503", group["name:day"])
        self.assertIn("29", group["name:day"])
        [group] = self.en_env["res.currency.rate"].read_group(
            domain, ["rate:sum"], ["name:year"]
        )
        self.assertEqual(group["name:year"], "1960")

    def test_mail_tracking_sends_common_era(self):
        # The client shows the B.E. year: the server must send a valid C.E. date
        tracking = self.th_env["mail.tracking.value"].create(
            {
                "field": self.env["ir.model.fields"]._get(self.rate._name, "name").id,
                "mail_message_id": self.env["mail.message"]
                .create({"model": self.rate._name, "res_id": self.rate.id})
                .id,
                "field_desc": "Date",
                "field_type": "date",
                "old_value_datetime": False,
                "new_value_datetime": date(1960, 2, 29),
            }
        )
        self.assertEqual(tracking._get_display_value("new"), ["1960-02-29"])

    def test_stored_dates_unchanged(self):
        self.assertEqual(
            self.th_env["res.currency.rate"]
            .browse(self.rate.id)
            .read(["name"])[0]["name"],
            date(1960, 2, 29),
        )
