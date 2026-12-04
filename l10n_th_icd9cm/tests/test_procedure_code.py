#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestProcedureCode(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.system = ref("l10n_th_icd9cm.system_icd_9_cm")
        cls.chapter = ref("l10n_th_icd9cm.chapter_1")
        Code = cls.env["ni.procedure.code"]
        vals = {"system_id": cls.system.id, "chapter_id": cls.chapter.id}
        cls.left = Code.create(
            dict(vals, code="TS.92", name="Zytest puncture; Left ventricle")
        )
        cls.right = Code.create(
            dict(vals, code="TS.92", name="Zytest puncture; Right ventricle")
        )
        cls.other = Code.create(dict(vals, code="TS.93", name="Zytest drainage"))

    def _search(self, name):
        found = self.env["ni.procedure.code"].name_search(name, limit=None)
        return self.env["ni.procedure.code"].browse([r[0] for r in found])

    def test_code_simplify(self):
        self.assertEqual(self.left.code_simplify, "TS92")
        self.assertEqual(self.left.chapter_id, self.chapter)

    def test_name_search_by_code(self):
        self.assertEqual(self._search("TS.92"), self.left | self.right)
        self.assertEqual(self._search("TS92"), self.left | self.right)

    def test_name_search_by_words(self):
        self.assertEqual(self._search("zytest left"), self.left)
        self.assertEqual(self._search("Zytest drainage"), self.other)

    def test_same_code_other_name(self):
        # a procedure code can have several names; the same code and name cannot
        self.assertEqual(self.left.code, self.right.code)

    def test_chapter_display_name(self):
        self.assertEqual(
            self.chapter.display_name, "1. Operations on the nervous system (01-05)"
        )
        self.assertIn(self.left, self.chapter.code_ids)
