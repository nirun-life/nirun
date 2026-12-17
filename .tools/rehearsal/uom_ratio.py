"""Write the conversion ratio of every Nirun and user-created unit (Odoo shell).

The field set of uom.uom changes at 19.0, so the snapshot hash cannot show
whether conversions survived.
"""

import json
import os

env = globals()["env"]
units = env["uom.uom"].with_context(active_test=False, lang="en_US").search([])
xmlids = units.get_external_id()
result = {}
for unit in units:
    module = xmlids[unit.id].split(".")[0]
    if module and not module.startswith("ni_"):
        continue
    # Quantity in the reference unit: 1 / factor up to 18.0, factor from 19.0
    ratio = 1 / unit.factor if "uom_type" in unit._fields else unit.factor
    result[str(unit.id)] = [unit.name, ratio]
with open(os.environ["UOM_OUT"], "w", encoding="utf-8") as out:
    json.dump(result, out)
env.cr.rollback()
