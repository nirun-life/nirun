#  Copyright (c) 2026 NSTDA
"""Fix the size of the week, month and year units.

Up to 16.0.0.1.0 the data file gave the number of working days in ``factor``, but
for a unit bigger than the reference (the day) ``factor`` is the inverse: 1 week
was 0.2 days. The records are ``noupdate``, so the corrected data file does not
change them; a unit nobody has edited since is fixed here.
"""

UNITS = {"product_uom_week": 5.0, "product_uom_month": 20.9, "product_uom_year": 251.0}


def migrate(cr, version):
    if not version:
        return
    for name, days in UNITS.items():
        cr.execute(
            """
            UPDATE uom_uom u SET factor = 1.0 / %s
              FROM ir_model_data d
             WHERE d.module = 'partner_income' AND d.name = %s
               AND d.model = 'uom.uom' AND d.res_id = u.id AND u.factor = %s
            """,
            (days, name, days),
        )
