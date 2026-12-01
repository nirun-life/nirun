#  Copyright (c) 2026 NSTDA


def migrate(cr, version):
    """ni.reception.title is title_id from 19.0, like res.partner (ni_partner_title)"""
    cr.execute(
        """
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'ni_reception' AND column_name IN ('title', 'title_id')
        """
    )
    if {row[0] for row in cr.fetchall()} == {"title"}:
        cr.execute("ALTER TABLE ni_reception RENAME COLUMN title TO title_id")
