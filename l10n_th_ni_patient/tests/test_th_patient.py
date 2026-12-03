#  Copyright (c) 2026 NSTDA

from stdnum.th import pin

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


def make_pin(body):
    """A valid Thai citizen ID made from 12 digits (test data only)."""
    return body + pin.calc_check_digit(body)


def card_data(identifier, birthdate="25100315", expire="25700101", **extra):
    """A card string as the reader sends it: 23 fields separated by '#'."""
    fields = [""] * 23
    fields[0] = identifier
    fields[1] = extra.get("title", "")
    fields[2] = extra.get("firstname", "สมชาย")
    fields[4] = extra.get("lastname", "ทดสอบ")
    fields[6] = "Somchai"
    fields[8] = "Thotsop"
    fields[9] = "99/1"
    fields[10] = "หมู่ที่ 1"
    fields[13] = "ถนนทดสอบ"
    fields[14] = "ตำบลทดสอบ"
    fields[15] = "อำเภอทดสอบ"
    fields[16] = "จังหวัดทดสอบ"
    fields[18] = birthdate
    fields[19] = "อำเภอทดสอบ"
    fields[20] = "25600101"
    fields[21] = expire
    fields[22] = "1234-56-78901234"
    return "#".join(fields)


@tagged("-at_install", "post_install")
class TestThaiPatient(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.th = cls.env.ref("base.th")
        cls.pin_1 = make_pin("110170000001")
        cls.pin_2 = make_pin("110170000002")
        cls.patient = cls.env["ni.patient"].create(
            {
                "name": "Thai Test Patient",
                "nationality_id": cls.th.id,
                "identification_id": cls.pin_1,
            }
        )

    def test_new_patient_nationality(self):
        # ni_patient gives the company country; Thailand is the usual setup
        self.env.company.country_id = self.th
        defaults = self.env["ni.patient"].default_get(["nationality_id"])
        self.assertEqual(defaults["nationality_id"], self.th.id)

    def test_thai_id_is_validated_and_compacted(self):
        self.patient.identification_id = pin.format(self.pin_2)
        self.assertEqual(self.patient.identification_id, self.pin_2)
        self.assertEqual(self.patient.display_identification_id, pin.format(self.pin_2))
        with self.assertRaises(ValidationError):
            self.patient.identification_id = self.pin_2[:-1] + str(
                (int(self.pin_2[-1]) + 1) % 10
            )

    def test_foreign_id_is_not_validated(self):
        self.patient.write(
            {"nationality_id": self.env.ref("base.la").id, "identification_id": "X1"}
        )
        self.assertEqual(self.patient.display_identification_id, "X1")

    def test_unique_check_on_an_existing_patient(self):
        self.assertTrue(self.patient._is_unique())
        other = self.env["ni.patient"].new(
            {
                "name": "Other Thai Patient",
                "nationality_id": self.th.id,
                "identification_id": self.pin_1,
            }
        )
        self.assertFalse(other._is_unique())

    def test_parse_card_data(self):
        values = self.env["ni.patient.smartcard"].parse_card_data(card_data(self.pin_2))
        self.assertEqual(values["identifier"], self.pin_2)
        self.assertEqual(values["firstname"], "สมชาย")
        self.assertEqual(values["lastname"], "ทดสอบ")
        self.assertEqual(str(values["birthdate"]), "1967-03-15")
        self.assertEqual(str(values["card_expire_date"]), "2027-01-01")
        self.assertEqual(values["street"], "99/1 หมู่ที่ 1 ถนนทดสอบ")

    def test_card_title(self):
        title = self.env["res.partner.title"].create({"name": "นาย"})
        card = self.env["ni.patient.smartcard"].create(
            {"card_data": card_data(self.pin_2, title="นาย")}
        )
        self.assertEqual(card.title_id, title)
        self.assertEqual(card.display_name, "นาย สมชาย ทดสอบ")

    def test_lifelong_card_and_unknown_birth_day(self):
        # Cards of people over 70 never expire (99999999); a birth date may
        # only give the year (25100000).
        values = self.env["ni.patient.smartcard"].parse_card_data(
            card_data(self.pin_2, birthdate="25100000", expire="99999999")
        )
        self.assertFalse(values["card_expire_date"])
        self.assertEqual(str(values["birthdate"]), "1967-01-01")

    def test_card_links_and_writes_to_the_patient(self):
        card = self.env["ni.patient.smartcard"].create(
            {"card_data": card_data(self.pin_1)}
        )
        self.assertEqual(card.patient_id, self.patient)
        self.assertEqual(card.read_date, card.create_date.date())
        self.assertEqual(card.name, "สมชาย ทดสอบ")
        card.update_to()
        self.assertEqual(str(self.patient.birthdate), "1967-03-15")

    def test_card_without_a_last_name(self):
        card = self.env["ni.patient.smartcard"].create(
            {"card_data": card_data(self.pin_2, lastname="")}
        )
        self.assertEqual(card.name, "สมชาย")
        self.assertFalse(card.patient_id)

    def test_link_several_cards(self):
        cards = self.env["ni.patient.smartcard"].create(
            [
                {"card_data": card_data(self.pin_2)},
                {"card_data": card_data(self.pin_2)},
            ]
        )
        patient = self.env["ni.patient"].create(
            {
                "name": "Card Patient",
                "nationality_id": self.th.id,
                "identification_id": self.pin_2,
            }
        )
        cards.link_patient()
        self.assertEqual(cards.patient_id, patient)

    def test_new_card_log_has_no_read_date_yet(self):
        card = self.env["ni.patient.smartcard"].new(
            {"card_data": card_data(self.pin_2)}
        )
        self.assertFalse(card.read_date)


@tagged("-at_install", "post_install")
class TestSmartCardCompanies(TransactionCase):
    """A patient exists once per company: a card links the one of its company."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        th = cls.env.ref("base.th")
        cls.clinic_a = cls.env.company
        cls.clinic_b = cls.env["res.company"].create({"name": "Clinic B"})
        cls.pin = make_pin("110170000009")
        Patient = cls.env["ni.patient"]
        cls.patient_a = Patient.create(
            {
                "name": "Patient in A",
                "company_id": cls.clinic_a.id,
                "nationality_id": th.id,
                "identification_id": cls.pin,
            }
        )
        cls.patient_b = Patient.with_company(cls.clinic_b).create(
            {
                "name": "Patient in B",
                "company_id": cls.clinic_b.id,
                "nationality_id": th.id,
                "identification_id": cls.pin,
            }
        )
        cls.reader = new_test_user(
            cls.env,
            login="card_reader_ab",
            groups="base.group_user,ni_patient.group_user,"
            "l10n_th_ni_patient.group_smartcard",
            company_id=cls.clinic_b.id,
            company_ids=[(6, 0, (cls.clinic_a | cls.clinic_b).ids)],
        )
        # working in Clinic B with both companies active
        cls.Card = (
            cls.env["ni.patient.smartcard"]
            .with_user(cls.reader)
            .with_context(allowed_company_ids=[cls.clinic_b.id, cls.clinic_a.id])
        )

    def test_new_log_links_the_patient_of_its_company(self):
        card = self.Card.create({"card_data": card_data(self.pin)})
        self.assertEqual(card.company_id, self.clinic_b)
        self.assertEqual(card.patient_id, self.patient_b)

    def test_batch_linking_uses_each_log_company(self):
        card_b = self.Card.create({"card_data": card_data(self.pin)})
        card_a = self.Card.with_context(
            allowed_company_ids=[self.clinic_a.id, self.clinic_b.id]
        ).create({"card_data": card_data(self.pin)})
        cards = (card_b | card_a).sudo()
        cards.write({"patient_id": False})
        cards.link_patient()
        self.assertEqual(cards[0].patient_id, self.patient_b)
        self.assertEqual(cards[1].patient_id, self.patient_a)

    def test_write_to_patient_stays_in_the_company(self):
        card = self.Card.create({"card_data": card_data(self.pin)})
        card.sudo().patient_id = False
        card.update_to()
        self.assertEqual(card.patient_id, self.patient_b)
        self.assertEqual(str(self.patient_b.birthdate), "1967-03-15")
        self.assertFalse(self.patient_a.birthdate)

    def test_wrong_existing_link_is_refused(self):
        card = self.Card.create({"card_data": card_data(self.pin)})
        card.sudo().patient_id = self.patient_a
        with self.assertRaises(ValidationError):
            card.update_to()
        self.assertFalse(self.patient_a.birthdate)
