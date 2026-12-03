#  Copyright (c) 2026 NSTDA

from stdnum.th import pin

from odoo.tests import TransactionCase, tagged

MODULE = "l10n_th_base_address"


def card_data(identifier, sub_district, district):
    fields = [""] * 23
    fields[0] = identifier
    fields[2], fields[4] = "สมหญิง", "ทดสอบ"
    fields[9] = "1/1"
    fields[14], fields[15], fields[16] = sub_district, district, "จังหวัดทดสอบ"
    fields[18], fields[20], fields[21] = "25200101", "25600101", "25700101"
    return "#".join(fields)


@tagged("-at_install", "post_install")
class TestPatientAddress(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.ao_nang_1 = ref(f"{MODULE}.city_th_810116_81180")
        cls.ao_nang_2 = ref(f"{MODULE}.city_th_810116_81210")
        cls.palace = ref(f"{MODULE}.city_th_100101_10200")
        cls.City = cls.env["res.city"]

    def _ids(self, name):
        return [r[0] for r in self.City.name_search(name, limit=50)]

    def test_display_name(self):
        self.assertEqual(
            self.palace.display_name,
            "แขวงพระบรมมหาราชวัง, เขตพระนคร, กรุงเทพมหานคร, 10200",
        )
        self.assertTrue(self.ao_nang_2.display_name.endswith("81210 (ม.7 - 8)"))

    def test_search_by_words_and_postcode(self):
        self.assertIn(self.ao_nang_1.id, self._ids("อ่าวนาง กระบี่"))
        self.assertEqual(self._ids("อ่าวนาง 81210"), self.ao_nang_2.ids)
        self.assertNotIn(self.palace.id, self._ids("อ่าวนาง"))

    def test_search_by_code(self):
        self.assertEqual(
            set(self._ids("/810116")), {self.ao_nang_1.id, self.ao_nang_2.id}
        )
        self.assertIn(self.palace.id, self._ids("/1001"))
        self.assertNotIn(self.ao_nang_1.id, self._ids("/1001"))

    def test_patient_address_from_the_city(self):
        patient = self.env["ni.patient"].new({"name": "Address Patient"})
        patient.city_id = self.ao_nang_2
        patient._onchange_th_city_id()
        self.assertEqual(patient.street2, "ต.อ่าวนาง")
        self.assertEqual(patient.city, "อ.เมืองกระบี่")
        self.assertEqual(patient.zip, "81210")
        self.assertEqual(patient.state_id, self.ao_nang_2.state_id)
        self.assertEqual(patient.country_id, self.env.ref("base.th"))

    def test_card_address(self):
        Card = self.env["ni.patient.smartcard"]
        pid = "110170000002"
        pid += pin.calc_check_digit(pid)
        # two postcodes: no city, only the province
        values = Card.parse_card_data(card_data(pid, "ตำบลอ่าวนาง", "อำเภอเมืองกระบี่"))
        self.assertFalse(values["city_id"])
        self.assertEqual(values["state_id"], self.ao_nang_1.state_id.id)
        values = Card.parse_card_data(card_data(pid, "แขวงพระบรมมหาราชวัง", "เขตพระนคร"))
        self.assertEqual(values["city_id"], self.palace.id)
        self.assertEqual(values["state_id"], self.palace.state_id.id)

    def test_card_writes_the_address_to_the_patient(self):
        pid = "110170000003"
        pid += pin.calc_check_digit(pid)
        patient = self.env["ni.patient"].create(
            {
                "name": "Card Address",
                "nationality_id": self.env.ref("base.th").id,
                "identification_id": pid,
            }
        )
        card = self.env["ni.patient.smartcard"].create(
            {"card_data": card_data(pid, "แขวงพระบรมมหาราชวัง", "เขตพระนคร")}
        )
        card.update_to()
        self.assertEqual(patient.city_id, self.palace)
        self.assertEqual(
            (patient.street2, patient.city, patient.zip),
            ("แขวงพระบรมมหาราชวัง", "เขตพระนคร", "10200"),
        )

    def _card_patient(self, pid, **vals):
        pid += pin.calc_check_digit(pid)
        patient = self.env["ni.patient"].create(
            dict(
                {
                    "name": "Card Address",
                    "nationality_id": self.env.ref("base.th").id,
                    "identification_id": pid,
                },
                **vals,
            )
        )
        card = self.env["ni.patient.smartcard"].create(
            {"card_data": card_data(pid, "ตำบลอ่าวนาง", "อำเภอเมืองกระบี่")}
        )
        return patient, card

    def test_card_keeps_the_patient_postcode(self):
        patient, card = self._card_patient(
            "110170000004", **self.env["res.partner"]._th_address_from_city(self.ao_nang_2)
        )
        card.update_to()
        self.assertEqual(patient.city_id, self.ao_nang_2)
        self.assertEqual(patient.zip, "81210")
        self.assertEqual(patient.street2, "ต.อ่าวนาง")

    def test_card_leaves_the_postcode_to_pick(self):
        patient, card = self._card_patient(
            "110170000005", **self.env["res.partner"]._th_address_from_city(self.palace)
        )
        card.update_to()
        self.assertFalse(patient.city_id)
        self.assertFalse(patient.zip)
        self.assertEqual(
            (patient.street2, patient.city), ("ต.อ่าวนาง", "อ.เมืองกระบี่")
        )
        self.assertEqual(patient.state_id, self.ao_nang_1.state_id)
