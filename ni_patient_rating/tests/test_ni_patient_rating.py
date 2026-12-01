#  Copyright (c) 2026 NSTDA

from werkzeug.urls import url_quote

from odoo.tests import common


class TestNiPatientRating(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.patient = cls.env["ni.patient"].create({"name": "Rating Test Patient"})
        enc_class = cls.env["ni.encounter.class"].search([], limit=1)
        cls.enc1 = cls.env["ni.encounter"].create(
            {"patient_id": cls.patient.id, "class_id": enc_class.id}
        )
        cls.enc2 = cls.env["ni.encounter"].create(
            {"patient_id": cls.patient.id, "class_id": enc_class.id}
        )

    def test_patient_rating_aggregates_encounter_ratings(self):
        r1 = self.enc1.rating_apply(4, token=self.enc1._rating_get_access_token())
        r2 = self.enc2.rating_apply(2, token=self.enc2._rating_get_access_token())
        # rating_ids' inverse (parent_res_id) is a plain Integer, not a Many2one,
        # so the ORM can't auto-invalidate the cached One2many on create; force it.
        self.patient.invalidate_recordset()

        self.assertEqual(r1.parent_res_model, "ni.patient")
        self.assertEqual(r1.parent_res_id, self.patient.id)
        self.assertEqual(set(self.patient.rating_ids.ids), {r1.id, r2.id})
        self.assertEqual(self.patient.rating_count, 2)
        self.assertEqual(self.patient.rating_avg, 3.0)

    def test_rating_link_only_for_a_finished_encounter(self):
        ratings = self.env["rating.rating"].search_count([])
        self.assertFalse(self.enc1.rating_link)
        self.assertFalse(self.enc1.rating_qrcode)
        # Reading the link of an unfinished encounter does not create a rating.
        self.assertEqual(self.env["rating.rating"].search_count([]), ratings)

        self.enc1.state = "finished"
        token = self.enc1._rating_get_access_token()
        self.assertEqual(
            self.enc1.rating_link,
            "%s/rate/%s/5" % (self.enc1.get_base_url(), token),
        )
        self.assertTrue(self.enc1.rating_qrcode.startswith("/report/barcode/?"))
        self.assertIn("barcode_type=QR", self.enc1.rating_qrcode)
        self.assertIn(
            url_quote(self.enc1.rating_link, safe=""), self.enc1.rating_qrcode
        )

        self.enc1.rating_apply(5, token=token)
        self.enc1.invalidate_recordset(["rating_link", "rating_qrcode"])
        self.assertFalse(self.enc1.rating_link)
        self.assertEqual(self.enc1.rating_last_value, 5)

    def test_send_rating_mail(self):
        self.patient.email = "rating.patient@example.com"
        self.enc1.state = "finished"
        self.enc1.action_send_rating_mail()
        token = self.enc1._rating_get_access_token()
        message = self.enc1.message_ids[:1]
        self.assertIn("/rate/%s/5" % token, message.body)
        self.assertIn(self.patient.partner_id, message.partner_ids)
        failed = self.env["mail.mail"].search(
            [("mail_message_id", "=", message.id), ("state", "=", "exception")]
        )
        self.assertFalse(failed, failed.failure_reason)
