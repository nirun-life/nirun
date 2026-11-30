#  Copyright (c) 2026 NSTDA


def migrate(cr, version):
    """Fix two units of the noupdate unit data on existing databases.

    - The microlitre was named "mL" like the millilitre: rename it while it
      still has the old English name, and the Thai name while it is the old one.
    - cm² had factor 0.0001 (1 m² = 0.0001 cm²): set 10000 while it is wrong.
    - mcg had the factor of mg (1 kg = 10^6): set 10^9 while it is wrong.
    """
    cr.execute(
        """
        UPDATE uom_uom u
           SET name = u.name || jsonb_build_object('en_US', 'mcL')
               || CASE WHEN u.name->>'th_TH' = 'มิลลิลิตร'
                       THEN jsonb_build_object('th_TH', 'ไมโครลิตร')
                       ELSE '{}'::jsonb END
          FROM ir_model_data d
         WHERE d.model = 'uom.uom'
           AND d.module = 'ni_medication'
           AND d.name = 'uom_mcl'
           AND d.res_id = u.id
           AND u.name->>'en_US' = 'mL'
        """
    )
    cr.execute(
        """
        UPDATE uom_uom u
           SET factor = 10000
          FROM ir_model_data d
         WHERE d.model = 'uom.uom'
           AND d.module = 'ni_medication'
           AND d.name = 'uom_sq_cm'
           AND d.res_id = u.id
           AND u.factor < 1
        """
    )
    cr.execute(
        """
        UPDATE uom_uom u
           SET factor = 1000000000
          FROM ir_model_data d
         WHERE d.model = 'uom.uom'
           AND d.module = 'ni_medication'
           AND d.name = 'uom_mcg'
           AND d.res_id = u.id
           AND u.factor = 1000000
        """
    )
