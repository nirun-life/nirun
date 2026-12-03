#  Copyright (c) 2026 NSTDA

import json
from unittest.mock import MagicMock, patch

from requests.exceptions import ConnectionError as RequestsConnectionError

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

GET = "odoo.addons.l10n_th_nhso_authen.models.ni_reception.requests.get"
PERSON = "1101700000010"  # a made-up test number


def answer(**extra):
    data = {
        "statusAuthen": True,
        "statusMessage": "พบข้อมูลการ authen",
        "personalId": PERSON,
        "fullName": "ทดสอบ ระบบ",
        "sex": "หญิง",
        "provinceCode": "4700",
        "mainInscl": "UCS",
        "subInscl": "NO-SUCH-SUB",
        "serviceHistories": [
            {
                "hcode": "99999",
                "serviceDate": "2026-01-05T09:30:00",
                "claimCode": "PP0000000001",
                "serviceCode": "PG0150001",
            },
            {
                "hcode": "99999",
                "serviceDate": "2026-01-04T09:30:00",
                "claimCode": "PP0000000002",
                "serviceCode": "PG0150001",
            },
        ],
    }
    data.update(extra)
    return data


def response(data):
    res = MagicMock()
    res.json.return_value = data
    res.raise_for_status.return_value = None
    return res


@tagged("-at_install", "post_install")
class TestNhsoAuthen(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.identifier = "99999"
        cls.config = cls.env["ir.config_parameter"].sudo()
        cls.config.set_param("l10n_th_nhso_authen.test_env", False)
        cls.reception = cls.env["ni.reception"].create(
            {
                "name": "NHSO Test",
                "identification_id": PERSON,
                "class_id": cls.env.ref("ni_patient.class_AMB").id,
                "period_start": "2026-01-05 03:00:00",
            }
        )

    def test_authen_fills_the_reception(self):
        with patch(GET, return_value=response(answer())) as get:
            self.reception.action_nhso_authen()
        args, kwargs = get.call_args
        self.assertTrue(args[0].endswith("/authencodeapi/CheckAuthenStatus"))
        self.assertNotIn(PERSON, args[0])
        self.assertEqual(kwargs["params"]["personalId"], PERSON)
        self.assertEqual(kwargs["params"]["serviceDate"], "2026-01-05")
        self.assertTrue(kwargs["timeout"])
        self.assertIn("Odoo/", kwargs["headers"]["User-Agent"])
        rec = self.reception
        self.assertEqual(rec.name, "ทดสอบ ระบบ")
        self.assertEqual(rec.gender, "female")
        self.assertEqual(rec.coverage_type_ids.mapped("code"), ["UCS"])
        self.assertEqual(rec.claim_code, "PP0000000001")

    def test_production_url_by_default(self):
        self.config.set_param("nhso_authen.base_url", False)
        with patch(GET, return_value=response(answer())) as get:
            self.reception.action_nhso_authen()
        self.assertTrue(get.call_args[0][0].startswith("https://pucws.nhso.go.th/"))
        self.config.set_param("nhso_authen.base_url", "https://test.nhso.go.th")
        with patch(GET, return_value=response(answer())) as get:
            self.reception.action_nhso_authen()
        self.assertTrue(get.call_args[0][0].startswith("https://test.nhso.go.th/"))

    def test_no_coverage_code_known(self):
        data = answer(mainInscl="NONE", subInscl="NONE")
        with patch(GET, return_value=response(data)):
            self.reception.action_nhso_authen()
        self.assertEqual(self.reception.name, "ทดสอบ ระบบ")
        self.assertFalse(self.reception.coverage_type_ids)

    def test_not_authenticated(self):
        data = answer(statusAuthen=False, statusMessage="ไม่พบข้อมูล")
        with patch(GET, return_value=response(data)):
            with self.assertRaisesRegex(ValidationError, "ไม่พบข้อมูล"):
                self.reception.action_nhso_authen()

    def test_network_error(self):
        with patch(GET, side_effect=RequestsConnectionError("down")):
            with self.assertRaises(ValidationError):
                self.reception.action_nhso_authen()

    def test_test_mode_sends_nothing(self):
        self.config.set_param("l10n_th_nhso_authen.test_env", True)
        self.config.set_param("nhso_authen.mock_data", json.dumps(answer()))
        with patch(GET) as get:
            self.reception.action_nhso_authen()
        get.assert_not_called()
        self.assertEqual(self.reception.claim_code, "PP0000000001")
