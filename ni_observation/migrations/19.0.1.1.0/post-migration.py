#  Copyright (c) 2026 NSTDA


def migrate(cr, version):
    """Flag the latest valued observation of each (patient, type) and
    (encounter, type) on existing data.

    Does nothing on a database that already has the flags (16.0.0.7.0)."""
    cr.execute(
        """
        UPDATE ni_observation o
           SET is_latest_patient = true
          FROM (
            SELECT DISTINCT ON (patient_id, type_id) id
              FROM ni_observation
             WHERE patient_id IS NOT NULL
               AND type_id IS NOT NULL
               AND value IS NOT NULL
               AND occurrence IS NOT NULL
             ORDER BY patient_id, type_id, occurrence DESC, id DESC
          ) l
         WHERE o.id = l.id
           AND NOT o.is_latest_patient
        """
    )
    cr.execute(
        """
        UPDATE ni_observation o
           SET is_latest_encounter = true
          FROM (
            SELECT DISTINCT ON (encounter_id, type_id) id
              FROM ni_observation
             WHERE encounter_id IS NOT NULL
               AND type_id IS NOT NULL
               AND value IS NOT NULL
               AND occurrence IS NOT NULL
             ORDER BY encounter_id, type_id, occurrence DESC, id DESC
          ) l
         WHERE o.id = l.id
           AND NOT o.is_latest_encounter
        """
    )
