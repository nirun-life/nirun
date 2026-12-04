#  Copyright (c) 2026 NSTDA

from psycopg2 import IntegrityError

from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged("-at_install", "post_install")
class TestPartnerLine(TransactionCase):
    def test_line_id_is_unique(self):
        Partner = self.env["res.partner"]
        Partner.create({"name": "Line A", "line": "test-line-id"})
        # partners without a LINE ID are not affected
        Partner.create([{"name": "No Line 1"}, {"name": "No Line 2"}])
        with self.assertRaises(IntegrityError), mute_logger("odoo.sql_db"):
            Partner.create({"name": "Line B", "line": "test-line-id"})
            self.env.flush_all()
