#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestPartnerIncome(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.day = cls.env.ref("uom.product_uom_day")

    def test_default_unit_is_day(self):
        partner = self.env["res.partner"].create({"name": "Income Partner"})
        self.assertEqual(partner.income_uom, self.day)
        self.assertEqual(partner.income_currency_id, self.env.company.currency_id)

    def test_working_time_units(self):
        # a week is 5 working days, a month 20.9 and a year 251
        for xmlid, days in (
            ("partner_income.product_uom_week", 5.0),
            ("partner_income.product_uom_month", 20.9),
            ("partner_income.product_uom_year", 251.0),
        ):
            unit = self.env.ref(xmlid)
            self.assertAlmostEqual(unit._compute_quantity(1, self.day), days, 2)
            self.assertAlmostEqual(self.day._compute_quantity(days, unit), 1, 2)
