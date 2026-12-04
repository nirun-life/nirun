#  Copyright (c) 2026 NSTDA
"""Load the ICD-9-CM codes of ``data/ni_procedure_code.csv`` once (D14, nirun#204).

The list is not in ``data:``: a data file is read again on every update of the
module. It is loaded at install, and by the 17.0 migration on a database that had
the module before (up to 16.0 the codes were demo data).

Codes the database already has are kept. A code with this module's XML ID is left as
it is; an ICD-9-CM code with the same code and name but without the XML ID (imported
another way) gets the XML ID. One code can have several names, so the code alone does
not identify a row. Only the missing codes are created.
"""

import csv
import logging
from os import path

_logger = logging.getLogger(__name__)

MODULE = "l10n_th_icd9cm"
MODEL = "ni.procedure.code"
BATCH = 5000


def code_rows():
    file = path.join(path.dirname(__file__), "data", "ni_procedure_code.csv")
    with open(file, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _drop_dangling_xmlids(cr):
    """XML IDs of codes deleted without the ORM would hide the missing codes."""
    cr.execute(
        """
        DELETE FROM ir_model_data d
         WHERE d.module = %s AND d.model = %s
           AND NOT EXISTS (SELECT 1 FROM ni_procedure_code c WHERE c.id = d.res_id)
        """,
        (MODULE, MODEL),
    )
    return cr.rowcount


def _xmlids(cr, model):
    cr.execute(
        "SELECT name, res_id FROM ir_model_data WHERE module = %s AND model = %s",
        (MODULE, model),
    )
    return dict(cr.fetchall())


def load_codes(env):
    """Create the codes the database does not have; return (created, attached)."""
    cr = env.cr
    Code = env[MODEL].with_context(lang="en_US", tracking_disable=True)
    system = env.ref(f"{MODULE}.system_icd_9_cm")
    if _drop_dangling_xmlids(cr):
        env.registry.clear_cache()
    known = _xmlids(cr, MODEL)
    chapters = _xmlids(cr, "ni.procedure.chapter")
    cr.execute(
        """
        SELECT COALESCE(code, ''), name->>'en_US', id FROM ni_procedure_code
         WHERE system_id = %s
        """,
        (system.id,),
    )
    linked = set(known.values())
    unlinked = {
        (code, name): id_ for code, name, id_ in cr.fetchall() if id_ not in linked
    }
    cr.execute("SELECT COALESCE(MAX(sequence), 0) FROM ni_procedure_code")
    sequence = cr.fetchone()[0]

    attach, todo = [], []
    for row in code_rows():
        sequence += 1
        if row["id"] in known:
            continue
        res_id = unlinked.get((row["code"], row["name"]))
        if res_id:
            attach.append(
                {
                    "xml_id": f"{MODULE}.{row['id']}",
                    "record": Code.browse(res_id),
                    "noupdate": True,
                }
            )
            continue
        todo.append((sequence, row))
    env["ir.model.data"]._update_xmlids(attach)

    for start in range(0, len(todo), BATCH):
        chunk = todo[start : start + BATCH]
        records = Code.create(
            [
                {
                    "sequence": seq,
                    "code": row["code"] or False,
                    "name": row["name"],
                    "chapter_id": chapters[row["chapter_id"]]
                    if row["chapter_id"]
                    else False,
                    "system_id": system.id,
                }
                for seq, row in chunk
            ]
        )
        env["ir.model.data"]._update_xmlids(
            [
                {"xml_id": f"{MODULE}.{row['id']}", "record": rec, "noupdate": True}
                for (_seq, row), rec in zip(chunk, records, strict=True)
            ]
        )
        env.flush_all()
        env.invalidate_all()
    _logger.info(
        "ICD-9-CM codes: %s created, %s existing linked", len(todo), len(attach)
    )
    return len(todo), len(attach)


def post_init_hook(env):
    load_codes(env)
