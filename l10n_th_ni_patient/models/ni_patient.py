#  Copyright (c) 2021 NSTDA
import logging

from stdnum.exceptions import ValidationError as InvalidIdentificationID
from stdnum.th import pin

from odoo import api, fields, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class Patient(models.Model):
    _inherit = "ni.patient"

    smartcard_ids = fields.One2many(
        "ni.patient.smartcard", "patient_id", "Smart Card Reading Logs"
    )
    smartcard_id = fields.Many2one(
        "ni.patient.smartcard",
        "Last Smart Card Reading",
        help="This patent info refer to Smartcard's Log",
    )
    smartcard_count = fields.Integer(compute="_compute_smartcard_card")

    def _compute_smartcard_card(self):
        for rec in self:
            rec.smartcard_count = len(rec.smartcard_ids)

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        if "nationality_id" in fields and "nationality_id" not in res:
            res["nationality_id"] = self.env.ref("base.th").id
        return res

    display_identification_id = fields.Char(
        store=True, index="trigram", compute="_compute_display_identification_id"
    )

    @api.onchange("identification_id")
    def _onchange_identification_id_check(self):
        if self.identification_id:
            try:
                self._check_identification_id()
            except ValidationError:
                return {
                    "warning": {
                        "title": self.env._("Warning!"),
                        "message": self.env._(
                            "Invalid identification number for Thailand "
                            "nationality person"
                        ),
                    }
                }
            if not self._is_unique():
                return {
                    "warning": {
                        "title": self.env._("Warning!"),
                        "message": self.env._(
                            "Patient's identification ID must be unique!"
                        ),
                    }
                }
            if not self.id:
                self.link_smartcard()

    def link_smartcard(self):
        for rec in self.filtered("identification_id"):
            card = self.env["ni.patient.smartcard"].search(
                [
                    ("identifier", "=", rec.identification_id),
                    ("company_id", "=", rec.company_id.id),
                ],
                order="create_date desc",
                limit=1,
            )
            if card:
                card.update_to(rec)
                rec.smartcard_id = card

    def _is_unique(self):
        self.ensure_one()
        identification = self.identification_id
        if self.nationality_id.code == "TH":
            identification = pin.compact(self.identification_id)
        domain = [
            ("company_id", "=", self.company_id.id),
            ("nationality_id", "=", self.nationality_id.id),
            ("identification_id", "=", identification),
        ]
        if self._origin.id:
            domain.append(("id", "!=", self._origin.id))
        return not bool(self.search(domain, limit=1))

    @api.depends("identification_id", "nationality_id")
    def _compute_display_identification_id(self):
        for rec in self:
            if rec.identification_id and rec.nationality_id.code == "TH":
                rec.display_identification_id = pin.format(rec.identification_id)
            else:
                rec.display_identification_id = rec.identification_id

    @api.constrains("identification_id", "nationality_id")
    def _check_identification_id(self):
        for rec in self:
            if not rec.identification_id or rec.nationality_id.code != "TH":
                continue
            try:
                pin.validate(rec.identification_id)
                if pin.compact(rec.identification_id) != rec.identification_id:
                    _logger.debug(
                        "Compact Identification No. from %s to %s",
                        rec.identification_id,
                        pin.compact(rec.identification_id),
                    )
                    rec.identification_id = pin.compact(rec.identification_id)
            except InvalidIdentificationID:
                _logger.debug(
                    "Identification No. %s [is_valid=%s]",
                    rec.identification_id,
                    pin.is_valid(rec.identification_id),
                )
                raise ValidationError(
                    self.env._(
                        "Invalid identification number for Thailand nationality person"
                    )
                ) from InvalidIdentificationID
