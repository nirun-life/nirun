#  Copyright (c) 2026 NSTDA
"""Load the code list, which was not loaded by the module up to 16.0 (D14)."""

from odoo import SUPERUSER_ID, api

from odoo.addons.l10n_th_icd10tm.hooks import load_codes  # pylint: disable=W8150


def migrate(cr, version):
    if not version:
        return
    load_codes(api.Environment(cr, SUPERUSER_ID, {}))
