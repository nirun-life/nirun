#  Copyright (c) 2026 NSTDA

from odoo import fields, models


class City(models.Model):
    _inherit = "res.city"

    district_code = fields.Char(help="Thai district (amphoe/khet) code, 4 digits")
    sub_district_code = fields.Char(
        index=True, help="Thai sub-district (tambon/khwaeng) code, 6 digits"
    )
    zip_area = fields.Char(
        "Postcode Area",
        help="Part of the sub-district this postcode serves, when a sub-district "
        "has more than one postcode",
    )
