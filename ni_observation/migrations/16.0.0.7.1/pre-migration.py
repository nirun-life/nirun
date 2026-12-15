#  Copyright (c) 2026 NSTDA


def migrate(cr, version):
    """Drop ``parent_path``, which ``ni.observation`` no longer has.

    The latest-observation views select ``o.*``. Odoo drops the column of a removed
    field after the views are built, with ``CASCADE``, and does not always create the
    views again. Dropped here, the views are rebuilt without it by ``init()``.
    """
    cr.execute("ALTER TABLE ni_observation DROP COLUMN IF EXISTS parent_path CASCADE")
