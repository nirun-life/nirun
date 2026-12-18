#  Copyright (c) 2026 NSTDA

from lxml import html as lxml_html

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestSummaryReports(TransactionCase):
    """Each report renders on an encounter with data from its dependencies."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.performer = env["hr.employee"].create(
            {"name": "Dr. Summary", "job_title": "Physician"}
        )
        cls.patient = env["ni.patient"].create(
            {"partner_id": env["res.partner"].create({"name": "Summary P."}).id}
        )
        cls.encounter = env["ni.encounter"].create(
            {
                "patient_id": cls.patient.id,
                "class_id": env.ref("ni_patient.class_AMB").id,
                "performer_id": cls.performer.id,
                "chief_complaint": "Summary headache",
            }
        )
        condition_code = env["ni.condition.code"].create(
            {"name": "Summary Hypertension", "code": "SUM-HT"}
        )
        env["ni.condition"].create(
            {
                "patient_id": cls.patient.id,
                "encounter_id": cls.encounter.id,
                "name": condition_code.name,
                "code_id": condition_code.id,
                "is_problem": True,
            }
        )
        env["ni.allergy"].create(
            {
                "patient_id": cls.patient.id,
                "code_id": env["ni.allergy.code"]
                .create({"name": "Summary Peanut", "code": "SUM-PN"})
                .id,
            }
        )
        env["ni.procedure"].create(
            {
                "patient_id": cls.patient.id,
                "encounter_id": cls.encounter.id,
                "performer_ref": f"hr.employee,{cls.performer.id}",
                "code_id": env["ni.procedure.code"]
                .create({"name": "Summary Dressing", "code": "SUM-DR"})
                .id,
            }
        )

        # one procedure still running (no end), one finished the same day
        env["ni.procedure"].create(
            {
                "patient_id": cls.patient.id,
                "encounter_id": cls.encounter.id,
                "performer_ref": f"hr.employee,{cls.performer.id}",
                "code_id": env["ni.procedure.code"]
                .create({"name": "Summary Injection", "code": "SUM-IJ"})
                .id,
                "period_start": cls.encounter.period_start,
                "period_end": cls.encounter.period_start,
            }
        )

    def _render(self, xmlid):
        html, report_type = self.env["ir.actions.report"]._render_qweb_html(
            xmlid, self.encounter.ids
        )
        self.assertEqual(report_type, "html")
        return html

    def test_summary_report(self):
        html = self._render("ni_patient_summary_report.action_report_summary")
        for text in (
            b"Summary P.",
            b"Summary headache",
            b"Summary Hypertension",
            b"Summary Peanut",
            b"Summary Dressing",
            b"Summary Injection",
            b"Dr. Summary",
        ):
            self.assertIn(text, html)

    def test_summary_shows_performer_in_each_procedure_cell(self):
        self.env["ni.procedure"].create(
            {
                "patient_id": self.patient.id,
                "encounter_id": self.encounter.id,
                "performer_ref": f"ni.patient,{self.patient.id}",
                "code_id": self.env["ni.procedure.code"]
                .create({"name": "Self exercise", "code": "SUM-EX"})
                .id,
            }
        )
        report = lxml_html.fromstring(
            self._render("ni_patient_summary_report.action_report_summary")
        )
        for name, performer in [
            ("Self exercise", "Summary P."),
            ("Summary Dressing", "Dr. Summary"),
        ]:
            cells = report.xpath("//td[span[normalize-space(.)=$name]]", name=name)
            self.assertEqual(len(cells), 1)
            self.assertIn(performer, cells[0].text_content())

    def test_referral_report(self):
        html = self._render("ni_patient_summary_report.action_report_referral")
        self.assertIn(b"Summary P.", html)
        self.assertIn(b"Summary headache", html)

    def test_medical_certificate(self):
        self.encounter.company_id.med_cert_diagnosis = "all"
        html = self._render(
            "ni_patient_summary_report.action_report_medical_certificate"
        )
        self.assertIn(b"Summary P.", html)
        self.assertIn(b"Dr. Summary", html)

    def test_signature_list(self):
        html = self._render("ni_patient_summary_report.action_report_patient_list")
        self.assertIn(b"Summary P.", html)
