#  Copyright (c) 2026 NSTDA
"""Keep the Thai addresses of a database that used OCA ``l10n_th_base_location``.

The cutover (nirun-life/nirun#211, step C.3) copies, on 16.0 and before the OCA
modules are uninstalled::

    CREATE TABLE nirun_mig_city_zip AS
    SELECT z.id, z.city_id, z.name AS zip, z.district_code, z.sub_district_code
      FROM res_city_zip z;
    CREATE TABLE nirun_mig_partner_zip AS
    SELECT p.id AS partner_id, p.zip_id, p.city_id
      FROM res_partner p WHERE p.zip_id IS NOT NULL;

The OCA ``res.city`` rows have no XML ID, so they survive the uninstall. Before the
data file loads, each of them gets the XML ID of the row with the same
(sub-district code, postcode), so it is updated in place and partners keep it. A
sub-district with two postcodes had one OCA city: the second postcode gets a new row
and its partners are moved to it after the data file loads. Rows that cannot be
matched, and OCA cities with the same sub-district and postcode as another, are
listed in ``nirun_mig_address_review``; unmatched partners are left as they are. The
addresses as they were before the move are kept in ``nirun_mig_partner_address``.

OCA ``base_location`` puts a unique (name, state, country) constraint on
``res_city``. It stays in the database when the OCA modules are left for the
upgrade, which ``l10n_th_ni_patient_address`` 16.0 needs (it depends on them), and
it rejects the second postcode row of a sub-district, so it is dropped first.

Without the snapshot tables (a new database) the hooks do nothing.
"""

import csv
import logging
from os import path

from odoo.tools import SQL

_logger = logging.getLogger(__name__)

MODULE = "l10n_th_base_address"
LEGACY_CONSTRAINT = "res_city_name_state_country_uniq"


def _table_exists(cr, name):
    cr.execute("SELECT to_regclass(%s)", (name,))
    return bool(cr.fetchone()[0])


def dataset_keys():
    """{(sub_district_code, zipcode): XML ID name} of the data file."""
    file = path.join(path.dirname(__file__), "data", "res.city.csv")
    with open(file, encoding="utf-8") as f:
        return {
            (row["sub_district_code"], row["zipcode"]): row["id"]
            for row in csv.DictReader(f)
        }


def _review(cr, kind, legacy_id, key, note):
    cr.execute(
        """
        CREATE TABLE IF NOT EXISTS nirun_mig_address_review (
            kind varchar, legacy_id integer, sub_district_code varchar,
            zip varchar, note varchar
        )
        """
    )
    cr.execute(
        "INSERT INTO nirun_mig_address_review VALUES (%s, %s, %s, %s, %s)",
        (kind, legacy_id, key[0], key[1], note),
    )


def attach_legacy_cities(cr, keys):
    """Give each legacy city the XML ID of its (sub-district code, postcode)."""
    if not _table_exists(cr, "nirun_mig_city_zip"):
        return 0
    cr.execute(
        """
        SELECT s.city_id, s.sub_district_code, s.zip
          FROM nirun_mig_city_zip s
          JOIN res_city c ON c.id = s.city_id
         ORDER BY s.city_id, s.zip, s.id
        """
    )
    claimed_city, claimed_key, attached = set(), {}, 0
    for city_id, sub_district_code, zip_code in cr.fetchall():
        key = (sub_district_code or "", zip_code or "")
        name = keys.get(key)
        if not name:
            _review(cr, "city", city_id, key, "no dataset row")
            continue
        if key in claimed_key and claimed_key[key] != city_id:
            # two OCA cities with the same sub-district and postcode: the first
            # one is kept, partners of both move to it
            _review(cr, "city", city_id, key, "ambiguous: same key as another city")
            continue
        if city_id in claimed_city or key in claimed_key:
            # a second postcode of the same OCA city: a new row, partners move
            continue
        cr.execute(
            "SELECT res_id FROM ir_model_data WHERE module = %s AND name = %s",
            (MODULE, name),
        )
        if cr.fetchone():
            claimed_key[key] = None
            continue
        cr.execute(
            """
            INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
            VALUES (%s, %s, 'res.city', %s, false)
            """,
            (MODULE, name, city_id),
        )
        claimed_city.add(city_id)
        claimed_key[key] = city_id
        attached += 1
    _logger.info("%s legacy Thai cities kept", attached)
    return attached


def repoint_partners(env, keys):
    """Point each partner at the row of its old (sub-district code, postcode)."""
    cr = env.cr
    if not (
        _table_exists(cr, "nirun_mig_partner_zip")
        and _table_exists(cr, "nirun_mig_city_zip")
    ):
        return 0
    # the address as it was, for reconciliation
    cr.execute(
        """
        CREATE TABLE IF NOT EXISTS nirun_mig_partner_address AS
        SELECT p.id AS partner_id, p.street2, p.city, p.zip, p.state_id, p.city_id
          FROM res_partner p
          JOIN nirun_mig_partner_zip s ON s.partner_id = p.id
        """
    )
    cr.execute(
        """
        SELECT p.partner_id, z.sub_district_code, z.zip
          FROM nirun_mig_partner_zip p
          LEFT JOIN nirun_mig_city_zip z ON z.id = p.zip_id
          JOIN res_partner rp ON rp.id = p.partner_id
        """
    )
    moved = 0
    Partner = env["res.partner"].with_context(active_test=False)
    for partner_id, sub_district_code, zip_code in cr.fetchall():
        key = (sub_district_code or "", zip_code or "")
        city = env.ref(f"{MODULE}.{keys[key]}", False) if key in keys else None
        if not city:
            _review(cr, "partner", partner_id, key, "no dataset row")
            continue
        partner = Partner.browse(partner_id)
        if partner.city_id != city:
            partner.write(Partner._th_address_from_city(city))
            moved += 1
    _logger.info("%s partners moved to their postcode's city", moved)
    return moved


def drop_legacy_constraint(cr):
    """Drop OCA ``base_location``'s unique city name, if it is still there."""
    cr.execute(
        "SELECT 1 FROM pg_constraint WHERE conrelid = 'res_city'::regclass"
        " AND conname = %s",
        (LEGACY_CONSTRAINT,),
    )
    if not cr.fetchone():
        return False
    cr.execute(
        SQL(
            "ALTER TABLE res_city DROP CONSTRAINT %s", SQL.identifier(LEGACY_CONSTRAINT)
        )
    )
    _logger.info("OCA constraint %s dropped", LEGACY_CONSTRAINT)
    return True


def pre_init_hook(env):
    drop_legacy_constraint(env.cr)
    attach_legacy_cities(env.cr, dataset_keys())


def post_init_hook(env):
    repoint_partners(env, dataset_keys())
