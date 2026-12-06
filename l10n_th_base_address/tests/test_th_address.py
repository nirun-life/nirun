#  Copyright (c) 2026 NSTDA

from odoo.tests import Form, TransactionCase, tagged
from odoo.tools import SQL

from ..hooks import (
    LEGACY_CONSTRAINT,
    attach_legacy_cities,
    dataset_keys,
    drop_legacy_constraint,
    repoint_partners,
)

MODULE = "l10n_th_base_address"


@tagged("-at_install", "post_install")
class TestThaiAddress(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ao_nang_1 = cls.env.ref(f"{MODULE}.city_th_810116_81180")
        cls.ao_nang_2 = cls.env.ref(f"{MODULE}.city_th_810116_81210")
        cls.palace = cls.env.ref(f"{MODULE}.city_th_100101_10200")

    def test_dataset(self):
        cities = self.env["res.city"].search(
            [("country_id", "=", self.env.ref("base.th").id)]
        )
        self.assertEqual(len(cities), 7525)
        self.assertEqual(len(set(cities.mapped("sub_district_code"))), 7436)
        self.assertEqual(len(cities.state_id), 77)
        self.assertEqual(self.palace.name, "แขวงพระบรมมหาราชวัง, เขตพระนคร")
        self.assertEqual(self.palace.state_id.code, "TH-10")
        self.assertEqual(self.ao_nang_1.name, "ต.อ่าวนาง, อ.เมืองกระบี่")
        self.assertEqual(
            (self.ao_nang_1.district_code, self.ao_nang_1.sub_district_code),
            ("8101", "810116"),
        )

    def test_sub_district_with_two_postcodes(self):
        self.assertEqual(
            (self.ao_nang_1.zipcode, self.ao_nang_1.zip_area), ("81180", "ม.1 - 6")
        )
        self.assertEqual(
            (self.ao_nang_2.zipcode, self.ao_nang_2.zip_area), ("81210", "ม.7 - 8")
        )
        for zipcode, city in (("81180", self.ao_nang_1), ("81210", self.ao_nang_2)):
            found = self.env["res.city"].name_search(zipcode)
            self.assertIn(city.id, [r[0] for r in found])
            other = (self.ao_nang_1 | self.ao_nang_2) - city
            self.assertNotIn(other.id, [r[0] for r in found])

    def test_partner_address_from_the_city(self):
        form = Form(self.env["res.partner"])
        form.name = "Thai Address"
        form.country_id = self.env.ref("base.th")
        form.city_id = self.ao_nang_2
        partner = form.save()
        self.assertEqual(partner.street2, "ต.อ่าวนาง")
        self.assertEqual(partner.city, "อ.เมืองกระบี่")
        self.assertEqual(partner.zip, "81210")
        self.assertEqual(partner.state_id, self.ao_nang_2.state_id)

    def test_other_country_unchanged(self):
        self.env.ref("base.la").enforce_cities = True
        city = self.env["res.city"].create(
            {
                "name": "Vientiane",
                "zipcode": "01000",
                "country_id": self.env.ref("base.la").id,
            }
        )
        form = Form(self.env["res.partner"])
        form.name = "Lao Address"
        form.country_id = self.env.ref("base.la")
        form.street2 = "Unit 2"
        form.city_id = city
        partner = form.save()
        self.assertEqual((partner.street2, partner.city), ("Unit 2", "Vientiane"))

    def _legacy(self):
        """A database that used OCA l10n_th_base_location: one OCA city for a
        sub-district with two postcodes, a second OCA city with the same
        sub-district and postcode, and the #211 snapshot tables."""
        cr = self.env.cr
        th = self.env.ref("base.th")
        legacy = self.env["res.city"].create(
            {"name": "ต.ทดสอบ, อ.ทดสอบ", "country_id": th.id}
        )
        other = self.env["res.city"].create(
            {"name": "ต.ไม่มี, อ.ไม่มี", "country_id": th.id}
        )
        twin = self.env["res.city"].create(
            {"name": "ต.ทดสอบ, อ.ทดสอบ", "country_id": th.id}
        )
        cr.execute(
            """
            CREATE TABLE nirun_mig_city_zip
                (id int, city_id int, zip varchar, district_code varchar,
                 sub_district_code varchar)
            """
        )
        cr.execute(
            """
            INSERT INTO nirun_mig_city_zip VALUES
                (1, %s, '99901', '9999', '999901'),
                (2, %s, '99902', '9999', '999901'),
                (3, %s, '99999', '9998', '999801'),
                (4, %s, '99901', '9999', '999901')
            """,
            (legacy.id, legacy.id, other.id, twin.id),
        )
        partners = self.env["res.partner"].create(
            [
                {"name": f"Legacy {i}", "city_id": c.id}
                for i, c in enumerate((legacy, legacy, other, twin))
            ]
        )
        cr.execute(
            "CREATE TABLE nirun_mig_partner_zip "
            "(partner_id int, zip_id int, city_id int)"
        )
        for partner, zip_id in zip(partners, (1, 2, 3, 4), strict=True):
            cr.execute(
                "INSERT INTO nirun_mig_partner_zip VALUES (%s, %s, %s)",
                (partner.id, zip_id, partner.city_id.id),
            )
        # two dataset rows for the sub-district; the second one is new
        keys = {("999901", "99901"): "test_city_a", ("999901", "99902"): "test_city_b"}
        new = self.env["res.city"].create(
            {"name": "ต.ทดสอบ, อ.ทดสอบ", "zipcode": "99902", "country_id": th.id}
        )
        return legacy, other, twin, partners, keys, new

    def test_legacy_addresses_are_kept(self):
        legacy, other, twin, partners, keys, new = self._legacy()
        self.assertEqual(attach_legacy_cities(self.env.cr, keys), 1)
        self.assertEqual(self.env.ref(f"{MODULE}.test_city_a"), legacy)
        self.env["ir.model.data"].create(
            {
                "module": MODULE,
                "name": "test_city_b",
                "model": "res.city",
                "res_id": new.id,
            }
        )
        self.env.invalidate_all()
        self.assertEqual(repoint_partners(self.env, keys), 2)
        # first postcode: same city; second: the new row with its postcode
        self.assertEqual(partners[0].city_id, legacy)
        self.assertEqual((partners[1].city_id, partners[1].zip), (new, "99902"))
        self.assertEqual(partners[1].street2, "ต.ทดสอบ")
        # same sub-district and postcode as the first city: moved to it
        self.assertEqual(partners[3].city_id, legacy)
        # no dataset row: left as it was
        self.assertEqual(partners[2].city_id, other)
        cr = self.env.cr
        cr.execute(
            """
            SELECT kind, legacy_id, note FROM nirun_mig_address_review
             ORDER BY kind, legacy_id
            """
        )
        self.assertEqual(
            cr.fetchall(),
            [
                ("city", other.id, "no dataset row"),
                ("city", twin.id, "ambiguous: same key as another city"),
                ("partner", partners[2].id, "no dataset row"),
            ],
        )
        # the addresses as they were, for reconciliation
        cr.execute(
            "SELECT city_id, zip FROM nirun_mig_partner_address WHERE partner_id = %s",
            (partners[1].id,),
        )
        self.assertEqual(cr.fetchall(), [(legacy.id, None)])

    def test_legacy_constraint_dropped(self):
        cr = self.env.cr
        # a stand-in with the OCA name: the real unique (name, state_id,
        # country_id) cannot be created on the dataset, whose sub-districts with
        # two postcodes have two rows with the same name
        cr.execute(
            SQL(
                "ALTER TABLE res_city ADD CONSTRAINT %s UNIQUE (id, name)",
                SQL.identifier(LEGACY_CONSTRAINT),
            )
        )
        self.assertTrue(drop_legacy_constraint(cr))
        cr.execute(
            "SELECT 1 FROM pg_constraint WHERE conname = %s", (LEGACY_CONSTRAINT,)
        )
        self.assertFalse(cr.fetchall())
        self.assertFalse(drop_legacy_constraint(cr))

    def test_hooks_without_snapshot(self):
        keys = dataset_keys()
        self.assertEqual(len(keys), 7525)
        self.assertEqual(attach_legacy_cities(self.env.cr, keys), 0)
        self.assertEqual(repoint_partners(self.env, keys), 0)
