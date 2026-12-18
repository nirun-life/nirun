#  Copyright (c) 2026 NSTDA

from pathlib import Path
from runpy import run_path

from odoo.tests import TransactionCase

SCRIPT = Path(__file__).parents[1] / "migrations" / "16.0.0.2.0" / "pre-migration.py"


class TestProcedureMigration(TransactionCase):
    def setUp(self):
        super().setUp()
        self.cr.execute(
            """
            CREATE TEMP TABLE ni_procedure (
                id integer PRIMARY KEY,
                patient_id integer NOT NULL,
                performer_id integer
            ) ON COMMIT DROP
        """
        )
        self.cr.execute("SET LOCAL search_path TO pg_temp, public")

    def test_employee_only_upgrade_is_repeatable(self):
        self.cr.execute("INSERT INTO ni_procedure VALUES (1, 10, 42)")
        migrate = run_path(str(SCRIPT))["migrate"]
        migrate(self.cr, "16.0.0.1.1")
        migrate(self.cr, "16.0.0.1.1")
        self.cr.execute("SELECT * FROM ni_procedure")
        self.assertEqual(self.cr.fetchall(), [(1, 10, "hr.employee,42")])

    def test_preserves_both_types_of_performer(self):
        self.cr.execute("ALTER TABLE ni_procedure ADD COLUMN self_performer_id integer")
        self.cr.execute(
            "INSERT INTO ni_procedure VALUES (1, 10, NULL, 10), (2, 10, 42, NULL)"
        )
        run_path(str(SCRIPT))["migrate"](self.cr, "16.0.0.1.1")
        self.cr.execute("SELECT * FROM ni_procedure ORDER BY id")
        self.assertEqual(
            self.cr.fetchall(), [(1, 10, "ni.patient,10"), (2, 10, "hr.employee,42")]
        )

    def test_unknown_or_conflicting_performer_stops_upgrade(self):
        self.cr.execute("ALTER TABLE ni_procedure ADD COLUMN self_performer_id integer")
        for employee, patient in [(None, None), (42, 10), (None, 11)]:
            with self.subTest(employee=employee, patient=patient):
                with self.assertRaisesRegex(
                    ValueError, "ni.procedure 1"
                ), self.cr.savepoint():
                    self.cr.execute(
                        "INSERT INTO ni_procedure VALUES (1, 10, %s, %s)",
                        (employee, patient),
                    )
                    run_path(str(SCRIPT))["migrate"](self.cr, "16.0.0.1.1")
