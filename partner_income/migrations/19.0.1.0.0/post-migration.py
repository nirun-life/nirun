#  Copyright (c) 2026 NSTDA
"""Move the week, month and year units to the 19.0 UoM model.

Odoo 19 drops ``uom.category``, ``factor`` (now computed) and ``uom_type``: a unit is
``relative_factor`` times its ``relative_uom_id``. OpenUpgrade 19 (``uom``) keeps the
old columns as ``openupgrade_legacy_19_0_*`` but converts only units without an
xmlid. The three units of this module have one and ``data/uom_data.xml`` is
``noupdate``, so they are converted here: each points to the reference unit of its old
category (the day) with ``relative_factor = 1 / factor``, which keeps every conversion
the same (1 week = 5 days once the 16.0.0.1.1 fix has run).

Without the OpenUpgrade legacy columns (no OpenUpgrade run) this does nothing.
"""

import logging

from psycopg2 import sql

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

LEGACY = "openupgrade_legacy_19_0_"


def migrate(cr, version):
    if not version:
        return
    cr.execute(
        """
        SELECT count(*) FROM information_schema.columns
        WHERE table_name = 'uom_uom' AND column_name IN %s
        """,
        (tuple(LEGACY + c for c in ("category_id", "factor", "uom_type")),),
    )
    if cr.fetchone()[0] != 3:
        _logger.info("No OpenUpgrade legacy UoM columns: nothing to convert")
        return
    cr.execute(
        sql.SQL(
            """
            SELECT u.id, u.{factor},
                (
                    SELECT r.id FROM uom_uom r
                    WHERE r.{category} = u.{category}
                    AND r.{uom_type} = 'reference'
                    ORDER BY r.active DESC, r.id
                    LIMIT 1
                )
            FROM uom_uom u
            JOIN ir_model_data d
                ON d.model = 'uom.uom'
                AND d.res_id = u.id
                AND d.module = 'partner_income'
            WHERE u.{category} IS NOT NULL AND u.{factor} > 0
            """
        ).format(
            factor=sql.Identifier(LEGACY + "factor"),
            uom_type=sql.Identifier(LEGACY + "uom_type"),
            category=sql.Identifier(LEGACY + "category_id"),
        )
    )
    rows = cr.fetchall()
    env = api.Environment(cr, SUPERUSER_ID, {})
    for uom_id, factor, reference_id in rows:
        if reference_id and reference_id != uom_id:
            env["uom.uom"].browse(uom_id).write(
                {"relative_uom_id": reference_id, "relative_factor": 1.0 / factor}
            )
    _logger.info("Converted %s partner_income units of measure", len(rows))
