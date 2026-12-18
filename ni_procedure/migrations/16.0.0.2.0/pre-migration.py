#  Copyright (c) 2026 NSTDA

from odoo.tools.sql import column_exists


def migrate(cr, version):
    if not version or not column_exists(cr, "ni_procedure", "performer_id"):
        return

    cr.execute(
        """
        ALTER TABLE ni_procedure
            ADD COLUMN IF NOT EXISTS self_performer_id integer,
            ADD COLUMN IF NOT EXISTS performer_ref varchar
    """
    )
    cr.execute(
        """
        SELECT id FROM ni_procedure
         WHERE (performer_id IS NULL) = (self_performer_id IS NULL)
            OR self_performer_id <> patient_id
            OR performer_ref <> COALESCE('hr.employee,' || performer_id,
                                         'ni.patient,' || self_performer_id)
         LIMIT 1
    """
    )
    invalid = cr.fetchone()
    if invalid:
        raise ValueError(
            f"Missing or conflicting performer on ni.procedure {invalid[0]}"
        )

    cr.execute(
        """
        UPDATE ni_procedure
           SET performer_ref = COALESCE('hr.employee,' || performer_id,
                                        'ni.patient,' || self_performer_id)
         WHERE performer_ref IS NULL
    """
    )
    cr.execute(
        """
        ALTER TABLE ni_procedure
            ALTER COLUMN performer_ref SET NOT NULL,
            DROP COLUMN performer_id,
            DROP COLUMN self_performer_id
    """
    )
