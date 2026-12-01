#  Copyright (c) 2026 NSTDA

from odoo import fields, models


class RelatedPerson(models.Model):
    _inherit = "ni.patient.related.person"

    allow_appointment_booking = fields.Boolean(
        "Can Book Appointments",
        help="This person may book appointments for the patient on the website "
        "while the relationship is current (Since / Until).",
    )
