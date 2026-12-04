#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged

from ..hooks import MODULE, code_rows, load_codes


@tagged("-at_install", "post_install")
class TestLoadCodes(TransactionCase):
    def ref(self, name):
        return self.env.ref(f"{MODULE}.{name}")

    def test_codes_loaded(self):
        self.assertEqual(len(code_rows()), 41371)
        codes = self.env["ni.condition.code"].with_context(active_test=False)
        self.assertEqual(
            codes.search_count([("system_id", "=", self.ref("system_icd_10_tm").id)]),
            41371,
        )
        code = self.ref("A000")
        self.assertEqual(
            (code.code, code.code_simplify, code.type, code.level),
            ("A00.0", "A000", "code", 2),
        )
        self.assertEqual(code.parent_id, self.ref("A00"))
        self.assertEqual(code.block_id, self.ref("block_01_01"))
        self.assertEqual(code.chapter_id, self.ref("chapter_01"))
        self.assertEqual(self.ref("A00").type, "header")
        # a parent at the same level as its children
        self.assertEqual(self.ref("M8980").parent_id, self.ref("M898"))

    def test_load_again_creates_nothing(self):
        self.assertEqual(load_codes(self.env), (0, 0))

    def test_existing_codes_are_linked(self):
        # two codes imported another way (no XML ID), one code missing
        linked = self.ref("A000") | self.ref("A001")
        self.env["ir.model.data"].search(
            [("module", "=", MODULE), ("name", "in", ["A000", "A001"])]
        ).unlink()
        parent = self.ref("Z99")
        # deleted without the ORM: the XML ID is left behind
        self.env.cr.execute(
            "DELETE FROM ni_condition_code WHERE id = %s", (self.ref("Z999").id,)
        )
        self.env.invalidate_all()
        self.assertEqual(load_codes(self.env), (1, 2))
        self.assertEqual(self.ref("A000") | self.ref("A001"), linked)
        new = self.ref("Z999")
        self.assertEqual((new.code, new.parent_id), ("Z99.9", parent))
        self.assertEqual(
            self.env["ni.condition.code"].search_count([("code", "=", "A00.0")]), 1
        )
