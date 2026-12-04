#  Copyright (c) 2026 NSTDA

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestConditionCode(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.system = ref("l10n_th_icd10tm.system_icd_10_tm")
        cls.chapter = ref("l10n_th_icd10tm.chapter_01")
        cls.block = ref("l10n_th_icd10tm.block_01_01")
        Code = cls.env["ni.condition.code"]
        vals = {"system_id": cls.system.id, "block_id": cls.block.id}
        cls.header = Code.create(
            dict(vals, code="TS9", name="Zytest header", type="header")
        )
        cls.code = Code.create(
            dict(
                vals,
                code="TS9.0",
                name="Zytest disease of the left side",
                level=2,
                parent_id=cls.header.id,
            )
        )

    def _search(self, name):
        found = self.env["ni.condition.code"].name_search(name, limit=None)
        return self.env["ni.condition.code"].browse([r[0] for r in found])

    def test_code_fields(self):
        self.assertEqual(self.code.code_simplify, "TS90")
        self.assertEqual(self.code.chapter_id, self.chapter)
        self.assertEqual(self.code.type, "code")
        self.assertEqual(self.header.type, "header")
        self.assertEqual(self.code.parent_id, self.header)

    def test_name_search_by_code(self):
        self.assertEqual(self._search("TS9.0"), self.code)
        self.assertEqual(self._search("TS90"), self.code)
        self.assertEqual(self._search("TS9"), self.header | self.code)

    def test_name_search_by_words(self):
        self.assertEqual(self._search("zytest left"), self.code)

    def test_chapter_and_block(self):
        self.assertEqual(
            self.chapter.display_name,
            "Chapter I Certain infectious and parasitic diseases  (A00-B99)",
        )
        self.assertIn(self.block, self.chapter.block_ids)
        self.assertIn(self.code, self.block.code_ids)

    def test_block_recursion(self):
        child = self.env["ni.condition.block"].create(
            {
                "name": "Test sub-block",
                "system_id": self.system.id,
                "chapter_id": self.chapter.id,
                "parent_id": self.block.id,
            }
        )
        with self.assertRaises(UserError):
            self.block.parent_id = child
