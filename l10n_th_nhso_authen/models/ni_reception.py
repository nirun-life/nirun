#  Copyright (c) 2023 NSTDA
import json
import logging
from datetime import datetime

import requests
from requests.exceptions import RequestException

from odoo import fields, models, release
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)

TEST_BASE_URL = "https://test.nhso.go.th"
PROD_BASE_URL = "https://pucws.nhso.go.th"
PATH = "/authencodeapi/CheckAuthenStatus"
SERVICE_CODE = "PG0150001"
TIMEOUT = 15


def _nhso_error_kind(err):
    """The kind of error and the HTTP status, without the request URL."""
    response = getattr(err, "response", None)
    status = getattr(response, "status_code", None)
    return f"{type(err).__name__} {status}" if status else type(err).__name__


class Reception(models.Model):
    _inherit = "ni.reception"

    claim_code = fields.Char()
    name = fields.Char(required=False)

    def action_nhso_authen(self):
        self.ensure_one()
        service_code = SERVICE_CODE
        data = None
        try:
            data = self._nhso_check_authen(service_code)
        except (RequestException, ValueError) as err:
            # the error text holds the request URL, with the citizen ID in it:
            # log and show neither
            _logger.warning("NHSO authentication failed: %s", _nhso_error_kind(err))
        if data is None:
            # raised outside the except block, so no exception chain
            raise ValidationError(
                self.env._(
                    "Could not get the authentication from NHSO. "
                    "Please try again later."
                )
            )
        if not data.get("statusAuthen"):
            raise ValidationError(
                data.get("statusMessage") or self.env._("NHSO found no authentication")
            )

        coverage = self.env["ni.coverage.type"]
        cov_sub = coverage.search([("code", "=", data.get("subInscl"))], limit=1)
        cov_main = coverage.search([("code", "=", data.get("mainInscl"))], limit=1)
        prov = self.env["res.country.state"].search(
            [
                ("country_id.code", "=", "TH"),
                ("code", "=", f"TH-{(data.get('provinceCode') or '')[:2]}"),
            ],
            limit=1,
        )
        vals = {
            "identification_id": data["personalId"],
            "name": data["fullName"],
            "gender": "male" if data.get("sex") == "ชาย" else "female",
            "state_id": prov.id,
        }
        if cov_sub or cov_main:
            vals["coverage_type_ids"] = [fields.Command.set((cov_sub or cov_main).ids)]
        self.update(vals)

        for hist in data.get("serviceHistories") or []:
            service_date = datetime.strptime(hist["serviceDate"], "%Y-%m-%dT%H:%M:%S")
            if service_date.date() != self.period_start.date():
                continue
            if hist.get("serviceCode") != service_code:
                continue
            if hist.get("hcode") != self.company_id.identifier:
                continue
            self.write({"claim_code": hist["claimCode"]})
            break
        return data

    def _nhso_check_authen(self, service_code):
        """Ask NHSO for the authentication of this person on the service date.
        In test mode the configured sample answer is used and nothing is sent."""
        if self._test_env():
            return self._nhso_mock_data()
        config = self.env["ir.config_parameter"].sudo()
        base_url = (
            config.get_param("nhso_authen.base_url")
            or config.get_param("nsho_authen.base_url")
            or PROD_BASE_URL
        )
        response = requests.get(
            f"{base_url}{PATH}",
            params={
                "personalId": self.identification_id,
                "serviceDate": str(self.period_start.date()),
                "serviceCode": service_code,
            },
            headers=self._nhso_headers(),
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        return response.json()

    def _nhso_headers(self):
        try:
            headers = json.loads(
                self.env["ir.config_parameter"].sudo().get_param("nhso_authen.header")
                or "{}"
            )
        except ValueError:
            headers = {}
        headers.setdefault("Content-Type", "application/json")
        headers["User-Agent"] = f"Nirun/{release.major_version} Odoo/{release.version}"
        return headers

    def _nhso_mock_data(self):
        mock = self.env["ir.config_parameter"].sudo().get_param("nhso_authen.mock_data")
        return json.loads(mock) if mock else self.dummy_json()

    def _test_env(self):
        return (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("l10n_th_nhso_authen.test_env", default=False)
        )

    def dummy_json(self):
        data = """
{
    "statusAuthen": true,
    "statusMessage": "พบข้อมูลการ authen",
    "personalId": "14799XXXXXXX6",
    "firstName": "อัมพร",
    "lastName": "จาเพียญราชา",
    "fullName": "อัมพร จาเพียญราชา",
    "sex": "ชาย",
    "age": "23 ปี 7 เดือน 8 วัน",
    "nationCode": "099",
    "nationDescription": "ไทย",
    "provinceCode": "4700",
    "provinceName": "สกลนคร",
    "mainInscl": "UCS",
    "mainInsclName": "สิทธิหลักประกันสุขภาพแห่งชาติ",
    "subInscl": "89",
    "subInsclName": "ช่วงอายุ 12-59 ปี",
    "serviceHistories": [
        {
            "hcode": "13814",
            "hname": "รพ.ศิริราช",
            "serviceDate": "2023-10-06T15:16:38",
            "claimCode": "PP1015363237",
            "serviceCode": "PG0150001",
            "serviceName": "คัดกรองโควิดแบบ Antigen"
        },
        {
            "hcode": "13814",
            "hname": "รพ.ศิริราช",
            "serviceDate": "2021-12-20T16:50:57",
            "claimCode": "PP1015363259",
            "serviceCode": "PG0010066",
            "serviceName": "คัดกรองโควิดแบบ RTPCR"
        }
    ]
}
        """
        return json.loads(data)
