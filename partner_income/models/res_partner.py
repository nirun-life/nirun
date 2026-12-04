#  Copyright (c) 2021-2023 NSTDA

from odoo import fields, models


class Partner(models.Model):
    _inherit = "res.partner"

    def _get_default_income_uom(self):
        return self.env.ref("uom.product_uom_day", raise_if_not_found=False)

    def _get_income_uom_domain(self):
        # the working time units: the hour and every unit based on it
        hour = self.env.ref("uom.product_uom_hour", raise_if_not_found=False)
        return [("id", "child_of", hour.ids)]

    income_currency_id = fields.Many2one(
        "res.currency", default=lambda self: self.env.company.currency_id
    )
    income = fields.Monetary(currency_field="income_currency_id", tracking=True)
    income_uom = fields.Many2one(
        "uom.uom",
        "Income per working time unit",
        default=lambda self: self._get_default_income_uom(),
        domain=lambda self: self._get_income_uom_domain(),
        required=False,
        tracking=True,
        help="Unit of measure for income",
    )
