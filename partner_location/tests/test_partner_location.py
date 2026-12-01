#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase


class TestPartnerLocation(TransactionCase):
    def test_google_maps_url(self):
        partner = self.env["res.partner"].create(
            {"name": "Clinic", "partner_latitude": 13.75, "partner_longitude": 100.5}
        )
        self.assertEqual(
            partner.google_maps_url,
            "https://www.google.com/maps?saddr=My Location&daddr=13.75,100.5",
        )
        action = partner.action_google_maps_dir()
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertEqual(action["url"], partner.google_maps_url)

    def test_no_url_without_both_coordinates(self):
        partners = self.env["res.partner"].create(
            [
                {"name": "No location"},
                {"name": "Latitude only", "partner_latitude": 13.75},
            ]
        )
        self.assertEqual(partners.mapped("google_maps_url"), [False, False])

    def test_company_location(self):
        company = self.env["res.company"].create({"name": "Hospital"})
        company.write({"partner_latitude": 18.79, "partner_longitude": 98.98})
        self.assertEqual(company.partner_id.partner_latitude, 18.79)
        self.assertEqual(company.google_maps_url, company.partner_id.google_maps_url)
        self.assertEqual(
            company.action_google_maps_dir()["url"], company.google_maps_url
        )
