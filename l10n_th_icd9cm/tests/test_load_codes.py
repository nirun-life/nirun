#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged

from ..hooks import MODULE, code_rows, load_codes


@tagged("-at_install", "post_install")
class TestLoadCodes(TransactionCase):
    def ref(self, name):
        return self.env.ref(f"{MODULE}.{name}")

    def test_codes_loaded(self):
        self.assertEqual(len(code_rows()), 16861)
        codes = self.env["ni.procedure.code"].with_context(active_test=False)
        self.assertEqual(
            codes.search_count([("system_id", "=", self.ref("system_icd_9_cm").id)]),
            16861,
        )
        left, right = self.ref("1272201"), self.ref("1282201")
        self.assertEqual((left.code, left.code_simplify), ("01.02", "0102"))
        self.assertEqual(right.code, left.code)
        self.assertNotEqual(right.name, left.name)
        self.assertEqual(left.chapter_id, self.ref("chapter_1"))
        no_code = self.ref("2330098")
        self.assertEqual((no_code.code, no_code.chapter_id.id), (False, False))

    def test_load_again_creates_nothing(self):
        self.assertEqual(load_codes(self.env), (0, 0))

    def test_existing_codes_are_linked(self):
        # two codes imported another way (no XML ID), one code missing; the two
        # rows share a code, so the name tells them apart
        linked = self.ref("1272201") | self.ref("1282201")
        self.env["ir.model.data"].search(
            [("module", "=", MODULE), ("name", "in", ["1272201", "1282201"])]
        ).unlink()
        # deleted without the ORM: the XML ID is left behind
        self.env.cr.execute(
            "DELETE FROM ni_procedure_code WHERE id = %s", (self.ref("2330098").id,)
        )
        self.env.invalidate_all()
        self.assertEqual(load_codes(self.env), (1, 2))
        self.assertEqual(self.ref("1272201").name, linked[0].name)
        self.assertEqual(self.ref("1282201").name, linked[1].name)
        self.assertEqual(self.ref("2330098").name, "Other oral evaluation, by report")
