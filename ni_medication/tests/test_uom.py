#  Copyright (c) 2026 NSTDA

from odoo.tests import common


class TestUom(common.TransactionCase):
    """Nirun medication units on the 19.0 UoM model."""

    def uom(self, xmlid):
        return self.env.ref(xmlid if "." in xmlid else f"ni_medication.{xmlid}")

    def test_relative_units(self):
        cases = [
            ("uom_ml", "uom.product_uom_litre", 0.001),
            ("uom_mcl", "uom.product_uom_litre", 0.000001),
            ("uom_mg", "uom.product_uom_kgm", 0.000001),
            ("uom_mcg", "uom.product_uom_kgm", 0.000000001),
            ("uom_sq_cm", "uom.product_uom_square_meter", 0.0001),
            ("uom_tablets", "uom.product_uom_unit", 1.0),
            ("uom_dose", "uom.product_uom_unit", 1.0),
        ]
        for xmlid, reference, relative_factor in cases:
            unit = self.uom(xmlid)
            self.assertEqual(unit.relative_uom_id, self.uom(reference), xmlid)
            self.assertAlmostEqual(unit.relative_factor, relative_factor, msg=xmlid)

    def test_every_unit_has_a_reference(self):
        units = self.env["ir.model.data"].search(
            [("module", "=", "ni_medication"), ("model", "=", "uom.uom")]
        )
        self.assertEqual(len(units), 46)
        for data in units:
            unit = self.env["uom.uom"].browse(data.res_id)
            self.assertTrue(unit.relative_uom_id, data.name)

    def test_dose_conversion(self):
        """Same results as the 16.0-18.0 factor-based data."""
        mg, mcg = self.uom("uom_mg"), self.uom("uom_mcg")
        self.assertAlmostEqual(mg._compute_quantity(1, mcg, round=False), 1000)
        ml, mcl = self.uom("uom_ml"), self.uom("uom_mcl")
        self.assertAlmostEqual(ml._compute_quantity(2.5, mcl, round=False), 2500)
        litre = self.uom("uom.product_uom_litre")
        self.assertAlmostEqual(ml._compute_quantity(500, litre, round=False), 0.5)
