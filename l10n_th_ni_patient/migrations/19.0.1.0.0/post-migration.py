#  Copyright (c) 2026 NSTDA


def migrate(cr, version):
    """The Smart Card Reader group is noupdate: put it under its privilege."""
    if not version:
        return
    cr.execute(
        """
        UPDATE res_groups g
           SET privilege_id = p.res_id
          FROM ir_model_data gd, ir_model_data p
         WHERE gd.module = 'l10n_th_ni_patient' AND gd.name = 'group_smartcard'
           AND gd.res_id = g.id AND g.privilege_id IS NULL
           AND p.module = 'l10n_th_ni_patient'
           AND p.name = 'res_groups_privilege_smartcard'
        """
    )
