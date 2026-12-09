#  Copyright (c) 2026 NSTDA
"""The latest-observation views pick one row per type, the same on every query."""

import psycopg2

from odoo import SUPERUSER_ID, api, fields, sql_db
from odoo.tests import common, tagged


class TestLatestObservation(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        partner = cls.env["res.partner"].create({"name": "Latest Test Patient"})
        cls.patient = cls.env["ni.patient"].create({"partner_id": partner.id})
        cls.encounter = cls._create_encounter(cls.patient)
        cls.type = cls.env["ni.observation.type"].create(
            {
                "name": "Latest Test",
                "code": "test-latest",
                "value_type": "int",
                "min": 0,
                "max": 100,
            }
        )

    @classmethod
    def _create_encounter(cls, patient):
        return cls.env["ni.encounter"].create(
            {
                "patient_id": patient.id,
                "class_id": cls.env.ref("ni_patient.class_IMP").id,
                "period_start": fields.Datetime.now(),
            }
        )

    def _observe(self, value, occurrence, patient=None, encounter=None):
        patient = patient or self.patient
        if encounter is None:
            encounter = self.encounter
        return self.env["ni.observation"].create(
            {
                "patient_id": patient.id,
                "encounter_id": encounter.id,
                "type_id": self.type.id,
                "occurrence": occurrence,
                "value_int": value,
            }
        )

    def _latest(self, model, field, record):
        self.env.flush_all()
        self.env.invalidate_all()
        return self.env[model].search(
            [(field, "=", record.id), ("type_id", "=", self.type.id)]
        )

    def test_latest_is_the_last_occurrence(self):
        self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-02 08:00:00")
        for model, field, record in (
            ("ni.patient.observation", "patient_id", self.patient),
            ("ni.encounter.observation", "encounter_id", self.encounter),
        ):
            self.assertEqual(self._latest(model, field, record).ids, [last.id])

    def test_same_occurrence_picks_the_last_record(self):
        """Two observations of a type at the same time, as created in one
        transaction: the view must not return a different row on the next query,
        or the patient and encounter forms fail to read it."""
        self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-01 08:00:00")
        for model, field, record in (
            ("ni.patient.observation", "patient_id", self.patient),
            ("ni.encounter.observation", "encounter_id", self.encounter),
        ):
            latest = self._latest(model, field, record)
            self.assertEqual(latest.ids, [last.id])
            self.assertEqual(latest.value_int, 2)
        # The patient form reads the one2many, then its rows by id: both must agree.
        rows = self.patient.patient_observation_ids.filtered(
            lambda o: o.type_id == self.type
        )
        self.assertEqual(rows.mapped("value_int"), [2])

    def _views(self):
        return (
            ("ni.patient.observation", "patient_id", self.patient),
            ("ni.encounter.observation", "encounter_id", self.encounter),
        )

    def test_later_occurrence_wins_over_higher_id(self):
        last = self._observe(1, "2025-01-02 08:00:00")
        self._observe(2, "2025-01-01 08:00:00")
        for model, field, record in self._views():
            self.assertEqual(self._latest(model, field, record).ids, [last.id])

    def test_newer_observation_without_value_is_ignored(self):
        last = self._observe(1, "2025-01-01 08:00:00")
        self._observe(0, "2025-01-02 08:00:00")
        for model, field, record in self._views():
            self.assertEqual(self._latest(model, field, record).ids, [last.id])

    def test_other_patient_does_not_hide_the_latest(self):
        partner = self.env["res.partner"].create({"name": "Latest Other Patient"})
        other_patient = self.env["ni.patient"].create({"partner_id": partner.id})
        other_encounter = self._create_encounter(other_patient)
        last = self._observe(1, "2025-01-01 08:00:00")
        self._observe(2, "2025-01-02 08:00:00", other_patient, other_encounter)
        for model, field, record in self._views():
            self.assertEqual(self._latest(model, field, record).ids, [last.id])

    def test_search_by_id_returns_only_the_latest(self):
        """The ORM reads these views by id, so a filter on id alone must
        still drop the rows that are not the latest of their group."""
        first = self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-02 08:00:00")
        self.env.flush_all()
        for model, _field, _record in self._views():
            rows = self.env[model].search([("id", "in", [first.id, last.id])])
            self.assertEqual(rows.ids, [last.id])
            self.assertEqual(rows.read(["value_int"])[0]["value_int"], 2)

    def test_encounter_view_skips_observation_without_encounter(self):
        no_encounter = self._observe(
            1, "2025-01-01 08:00:00", encounter=self.env["ni.encounter"]
        )
        self.env.flush_all()
        domain = [("id", "=", no_encounter.id)]
        self.assertFalse(self.env["ni.encounter.observation"].search(domain))
        self.assertTrue(self.env["ni.patient.observation"].search(domain))

    def test_compute_observation_on_many_rows(self):
        """Each latest row computes its own observation and history, also when
        several rows are read together."""
        other_type = self.type.copy({"name": "Latest Test 2", "code": "test-latest-2"})
        first = self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-02 08:00:00")
        other = self.env["ni.observation"].create(
            {
                "patient_id": self.patient.id,
                "encounter_id": self.encounter.id,
                "type_id": other_type.id,
                "occurrence": "2025-01-02 08:00:00",
                "value_int": 3,
            }
        )
        self.env.flush_all()
        self.env.invalidate_all()
        rows = self.env["ni.patient.observation"].search(
            [
                ("patient_id", "=", self.patient.id),
                ("type_id", "in", (self.type | other_type).ids),
            ]
        )
        self.assertEqual(len(rows), 2)
        by_type = {row.type_id: row for row in rows}
        self.assertEqual(by_type[self.type].observation_id, last)
        self.assertEqual(by_type[other_type].observation_id, other)
        self.assertEqual(by_type[self.type].history_ids, last.history_ids)
        self.assertIn(first, by_type[self.type].history_ids)
        self.assertEqual(by_type[other_type].history_count, len(other.history_ids))

    def _assert_latest(self, expected, patient=None, encounter=None, ob_type=None):
        ob_type = ob_type or self.type
        for model, field, record in (
            ("ni.patient.observation", "patient_id", patient or self.patient),
            ("ni.encounter.observation", "encounter_id", encounter or self.encounter),
        ):
            self.env.flush_all()
            self.env.invalidate_all()
            rows = self.env[model].search(
                [(field, "=", record.id), ("type_id", "=", ob_type.id)]
            )
            self.assertEqual(rows.ids, expected.ids, model)

    def _other_patient(self):
        partner = self.env["res.partner"].create({"name": "Latest Moved Patient"})
        patient = self.env["ni.patient"].create({"partner_id": partner.id})
        return patient, self._create_encounter(patient)

    def test_occurrence_change_moves_the_latest(self):
        first = self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-02 08:00:00")
        first.occurrence = "2025-01-03 08:00:00"
        self._assert_latest(first)
        first.occurrence = "2024-12-31 08:00:00"
        self._assert_latest(last)

    def test_emptied_value_promotes_the_previous(self):
        first = self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-02 08:00:00")
        last.value_int = 0
        self._assert_latest(first)
        last.value_int = 3
        self._assert_latest(last)

    def test_moved_observation_updates_both_groups(self):
        other_patient, other_encounter = self._other_patient()
        first = self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-02 08:00:00")
        last.write({"patient_id": other_patient.id, "encounter_id": other_encounter.id})
        self._assert_latest(first)
        self._assert_latest(last, other_patient, other_encounter)

        other_type = self.type.copy({"name": "Latest Moved", "code": "test-moved"})
        first.type_id = other_type
        self._assert_latest(self.env["ni.observation"])
        self._assert_latest(first, ob_type=other_type)

    def test_removed_encounter_leaves_the_encounter_view(self):
        first = self._observe(1, "2025-01-01 08:00:00")
        first.encounter_id = False
        self.env.flush_all()
        self.assertFalse(
            self.env["ni.encounter.observation"].search([("id", "=", first.id)])
        )
        self.assertEqual(
            self.env["ni.patient.observation"]
            .search([("patient_id", "=", self.patient.id)])
            .ids,
            first.ids,
        )

    def test_unlink_promotes_the_previous(self):
        first = self._observe(1, "2025-01-01 08:00:00")
        last = self._observe(2, "2025-01-02 08:00:00")
        last.unlink()
        self._assert_latest(first)

    def _sheet(self, occurrence, value):
        return self.env["ni.observation.sheet"].create(
            {
                "patient_id": self.patient.id,
                "encounter_id": self.encounter.id,
                "occurrence": occurrence,
                "observation_ids": [
                    (
                        0,
                        0,
                        {
                            "patient_id": self.patient.id,
                            "encounter_id": self.encounter.id,
                            "type_id": self.type.id,
                            "value_type": "int",
                            "value_int": value,
                        },
                    )
                ],
            }
        )

    def test_sheet_occurrence_moves_the_latest(self):
        early = self._sheet("2025-01-01 08:00:00", 1)
        late = self._sheet("2025-01-02 08:00:00", 2)
        self._assert_latest(late.observation_ids)
        early.occurrence = "2025-01-03 08:00:00"
        self._assert_latest(early.observation_ids)

    def test_deleted_sheet_promotes_the_previous(self):
        first = self._observe(1, "2025-01-01 08:00:00")
        sheet = self._sheet("2025-01-02 08:00:00", 2)
        self._assert_latest(sheet.observation_ids)
        sheet.unlink()
        self._assert_latest(first)

    def test_deleted_encounter_promotes_the_patient_previous(self):
        old_encounter = self._create_encounter(self.patient)
        first = self._observe(1, "2025-01-01 08:00:00", encounter=old_encounter)
        self._observe(2, "2025-01-02 08:00:00")
        self.encounter.unlink()
        self.env.flush_all()
        self.env.invalidate_all()
        rows = self.env["ni.patient.observation"].search(
            [("patient_id", "=", self.patient.id), ("type_id", "=", self.type.id)]
        )
        self.assertEqual(rows.ids, first.ids)

    def test_computed_observation_is_latest(self):
        type_a = self.type.copy({"name": "Latest Input A", "code": "test-latest-a"})
        type_b = self.type.copy({"name": "Latest Input B", "code": "test-latest-b"})
        type_sum = self.env["ni.observation.type"].create(
            {
                "name": "Latest Sum",
                "code": "test-latest-sum",
                "value_type": "int",
                "compute": True,
                "compute_code": "result = test_latest_a + test_latest_b",
                "child_ids": [(4, type_a.id), (4, type_b.id)],
                "min": 0,
                "max": 1000,
            }
        )
        sheet = self.env["ni.observation.sheet"].create(
            {
                "patient_id": self.patient.id,
                "encounter_id": self.encounter.id,
                "occurrence": "2025-01-01 08:00:00",
            }
        )
        for ob_type, value in ((type_a, 2), (type_b, 3)):
            self.env["ni.observation"].create(
                {
                    "sheet_id": sheet.id,
                    "patient_id": self.patient.id,
                    "encounter_id": self.encounter.id,
                    "type_id": ob_type.id,
                    "value_type": "int",
                    "value_int": value,
                }
            )
        computed = sheet.observation_ids.filtered(lambda o: o.type_id == type_sum)
        self.assertEqual(computed.value_int, 5)
        self._assert_latest(computed, ob_type=type_sum)


@tagged("post_install", "-at_install")
class TestLatestObservationConcurrency(common.TransactionCase):
    """Two committed REPEATABLE READ sessions write the same group."""

    def _cursor(self):
        cr = sql_db.db_connect(self.env.cr.dbname).cursor()
        self.addCleanup(cr.close)
        cr.execute("SET lock_timeout = '10s'")
        cr.commit()  # pylint: disable=invalid-commit
        return cr

    def setUp(self):
        super().setUp()
        cr = self._cursor()
        env = api.Environment(cr, SUPERUSER_ID, {})
        partner = env["res.partner"].create({"name": "Latest Race Patient"})
        patient = env["ni.patient"].create({"partner_id": partner.id})
        encounter = env["ni.encounter"].create(
            {
                "patient_id": patient.id,
                "class_id": env.ref("ni_patient.class_IMP").id,
                "period_start": fields.Datetime.now(),
            }
        )
        ob_type = env["ni.observation.type"].create(
            {"name": "Latest Race", "code": "test-latest-race", "value_type": "int"}
        )
        cr.commit()  # pylint: disable=invalid-commit
        self.addCleanup(self._cleanup, cr, encounter, patient, partner, ob_type)
        self.seed_cr = cr
        self.key = (patient.id, encounter.id, ob_type.id)

    def _cleanup(self, cr, encounter, patient, partner, ob_type):
        cr.rollback()
        cr.execute("DELETE FROM ni_observation WHERE type_id = %s", [ob_type.id])
        cr.execute(
            "DELETE FROM ni_observation_latest_lock WHERE type_id = %s", [ob_type.id]
        )
        encounter.env.invalidate_all()
        encounter.unlink()
        patient.unlink()
        partner.unlink()
        ob_type.unlink()
        cr.commit()  # pylint: disable=invalid-commit

    def _insert(self, cr, occurrence, value):
        cr.execute(
            """
            INSERT INTO ni_observation
                (patient_id, encounter_id, type_id, occurrence, value, value_int)
            VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
            """,
            [*self.key, occurrence, str(value), value],
            log_exceptions=False,
        )
        return cr.fetchone()[0]

    def _delete(self, cr, ob_id):
        cr.execute("DELETE FROM ni_observation WHERE id = %s", [ob_id])

    def _race(self, write_a, write_b):
        """A commits after B took its snapshot; B must fail, then retry."""
        a, b = self._cursor(), self._cursor()
        b.execute("SELECT 1 FROM ni_observation LIMIT 1")
        write_a(a)
        a.commit()  # pylint: disable=invalid-commit
        with self.assertRaises(psycopg2.errors.SerializationFailure):
            write_b(b)
        b.rollback()
        result = write_b(b)
        b.commit()  # pylint: disable=invalid-commit
        return result

    def _assert_flagged(self, expected_id):
        cr = self.seed_cr
        cr.rollback()
        patient_id, encounter_id, type_id = self.key
        for view, field, key in (
            ("ni_patient_observation", "patient_id", patient_id),
            ("ni_encounter_observation", "encounter_id", encounter_id),
        ):
            cr.execute(
                "SELECT id FROM %s WHERE %s = %%s AND type_id = %%s" % (view, field),
                [key, type_id],
            )
            self.assertEqual([r[0] for r in cr.fetchall()], [expected_id], view)

    def test_delete_and_insert_in_the_same_group(self):
        cr = self.seed_cr
        self._insert(cr, "2025-01-01 08:00:00", 1)
        third = self._insert(cr, "2025-01-03 08:00:00", 3)
        cr.commit()  # pylint: disable=invalid-commit
        second = self._race(
            lambda a: self._delete(a, third),
            lambda b: self._insert(b, "2025-01-02 08:00:00", 2),
        )
        self._assert_flagged(second)

    def test_two_first_readings(self):
        self._race(
            lambda a: self._insert(a, "2025-01-01 08:00:00", 1),
            lambda b: self._insert(b, "2025-01-01 07:00:00", 2),
        )
        self.seed_cr.execute(
            "SELECT id FROM ni_observation WHERE type_id = %s AND value_int = 1",
            [self.key[2]],
        )
        self._assert_flagged(self.seed_cr.fetchone()[0])
