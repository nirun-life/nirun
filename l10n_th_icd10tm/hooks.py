#  Copyright (c) 2026 NSTDA
"""Load the ICD-10-TM codes of ``data/ni_condition_code.csv`` once (D14, nirun#204).

The list is not in ``data:``: a data file is read again on every update of the
module. It is loaded at install, and by the 17.0 migration on a database that had
the module before.

Codes the database already has are kept. A code with this module's XML ID is left as
it is; an ICD-10-TM code with the same code but without the XML ID (imported another
way) gets the XML ID. Only the missing codes are created.
"""

import csv
import logging
from os import path

_logger = logging.getLogger(__name__)

MODULE = "l10n_th_icd10tm"
MODEL = "ni.condition.code"
BATCH = 5000


def code_rows():
    file = path.join(path.dirname(__file__), "data", "ni_condition_code.csv")
    with open(file, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _drop_dangling_xmlids(cr):
    """XML IDs of codes deleted without the ORM would hide the missing codes."""
    cr.execute(
        """
        DELETE FROM ir_model_data d
         WHERE d.module = %s AND d.model = %s
           AND NOT EXISTS (SELECT 1 FROM ni_condition_code c WHERE c.id = d.res_id)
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
    system = env.ref(f"{MODULE}.system_icd_10_tm")
    if _drop_dangling_xmlids(cr):
        env.registry.clear_cache()
    known = _xmlids(cr, MODEL)
    blocks = _xmlids(cr, "ni.condition.block")
    cr.execute(
        "SELECT code, id FROM ni_condition_code WHERE system_id = %s",
        (system.id,),
    )
    linked = set(known.values())
    unlinked = {code: id_ for code, id_ in cr.fetchall() if id_ not in linked}
    cr.execute("SELECT COALESCE(MAX(sequence), 0) FROM ni_condition_code")
    sequence = cr.fetchone()[0]

    attach, todo = [], []
    for row in code_rows():
        sequence += 1
        if row["id"] in known:
            continue
        if row["code"] in unlinked:
            res_id = unlinked[row["code"]]
            attach.append(
                {
                    "xml_id": f"{MODULE}.{row['id']}",
                    "record": Code.browse(res_id),
                    "noupdate": True,
                }
            )
            known[row["id"]] = res_id
            continue
        todo.append((sequence, row))
    env["ir.model.data"]._update_xmlids(attach)

    # create the codes whose parent exists, then their children, and so on
    created = 0
    while todo:
        rows = [
            (s, r) for s, r in todo if not r["parent_id"] or r["parent_id"] in known
        ]
        if not rows:
            raise ValueError(f"{MODULE}: no parent for {todo[0][1]['id']}")
        todo = [
            (s, r) for s, r in todo if r["parent_id"] and r["parent_id"] not in known
        ]
        for start in range(0, len(rows), BATCH):
            chunk = rows[start : start + BATCH]
            records = Code.create(
                [
                    {
                        "sequence": seq,
                        "code": row["code"],
                        "name": row["name"],
                        "type": row["type"],
                        "level": int(row["level"]),
                        "parent_id": known[row["parent_id"]]
                        if row["parent_id"]
                        else False,
                        "block_id": blocks[row["block_id"]],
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
            known.update(
                (row["id"], rec.id)
                for (_seq, row), rec in zip(chunk, records, strict=True)
            )
            created += len(records)
            env.flush_all()
            env.invalidate_all()
    if created:
        # the translations of the module were loaded before the codes existed
        env["ir.module.module"].search([("name", "=", MODULE)])._update_translations()
    _logger.info(
        "ICD-10-TM codes: %s created, %s existing linked", created, len(attach)
    )
    return created, len(attach)


def post_init_hook(env):
    load_codes(env)
