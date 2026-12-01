#  Copyright (c) 2023 NSTDA
from werkzeug.urls import url_encode

from odoo import _, api, fields, models


class Encounter(models.Model):
    _name = "ni.encounter"
    _inherit = ["ni.encounter", "rating.mixin"]

    rating_link = fields.Char("Link", compute="_compute_rating_link")
    rating_qrcode = fields.Char("QR Code", compute="_compute_rating_link")

    @api.depends("state", "rating_ids")
    def _compute_rating_link(self):
        for rec in self:
            # Only a finished encounter without a rating asks for one. Getting
            # the access token creates a pending rating, so do not ask earlier.
            if rec.state == "finished" and not rec.rating_count:
                rec.rating_link = "%s/rate/%s/5" % (
                    rec.get_base_url(),
                    rec._rating_get_access_token(),
                )
                rec.rating_qrcode = "/report/barcode/?%s" % url_encode(
                    {
                        "barcode_type": "QR",
                        "value": rec.rating_link,
                        "width": 200,
                        "height": 200,
                    }
                )
            else:
                rec.rating_link = False
                rec.rating_qrcode = False

    def action_rating(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "url": self.rating_link or "/rate/%s/5" % self._rating_get_access_token(),
            "name": _("Rating"),
        }

    def action_send_rating_mail(self):
        template = self.env.ref("ni_patient_rating.rating_ni_encounter_email_template")
        self.rating_send_request(template)

    def _rating_get_parent_field_name(self):
        return "patient_id"
