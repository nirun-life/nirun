# Thai Address Base (`l10n_th_base_address`)

## Purpose

Thai sub-districts and their postcodes as `res.city` rows on core
`base_address_extended`, so a Thai address is picked from one list and fills
sub-district, district, province and postcode. It replaces OCA `l10n_th_base_location`
and `base_location` (decision D13 on nirun-life/nirun#202) without any OCA dependency.

## Data

- **Source:**
  [thailand-geography-data/thailand-geography-json](https://github.com/thailand-geography-data/thailand-geography-json),
  version 1.3.0, commit `4ae194fbedf8738fa7550e8370ee169600f0896e` (2026-11-30), files
  `src/subdistricts.json` and `src/districts.json`.
- **Licence:** MIT, Copyright (c) 2023-Present Joe Takara (the dataset's `LICENSE`). The
  dataset states its source as the Thailand Post poster "รหัสไปรษณีย์ทั่วประเทศ
  จำแนกตามท้องที่" (status May 2018); postcodes and their areas are © Thailand Post.
- **Rows:** one `res.city` per (sub-district code, postcode): 7,525 rows for 7,436
  sub-districts. 86 sub-districts have more than one postcode (for example ต.อ่าวนาง:
  81180 for ม.1 - 6 and 81210 for ม.7 - 8); each postcode is its own row, with the area
  it serves in **Postcode Area**.
- **Names** follow the 16.0 data: `แขวงX, เขตY` in Bangkok, `ต.X, อ.Y` elsewhere.
  Provinces are core's `base.state_th_*`.
- `data/res.city.csv` is generated from the two files above by
  `scripts/gen_city_csv.py <dataset dir> <odoo>/odoo/addons/base/data/res.country.state.csv data/res.city.csv`.

## Main Components

- `res.city`: `district_code` (4 digits), `sub_district_code` (6 digits, indexed) and
  `zip_area`. Core search finds a row by name or postcode.
- `res.partner`: picking a Thai city puts the sub-district in `street2`, the district in
  `city`, and fills the postcode, province and country.
- Thailand gets `enforce_cities`, so the partner form shows the city list.

## Migration from OCA `l10n_th_base_location`

The cutover (nirun-life/nirun#211, step C.3) copies `nirun_mig_city_zip` and
`nirun_mig_partner_zip` on 16.0 before the OCA modules are uninstalled. When this module
is installed:

- `pre_init_hook`: each OCA city keeps its database row and gets the XML ID of its
  (sub-district code, postcode), so the data file updates it in place.
- `post_init_hook`: each partner is pointed at the row of its old (sub-district code,
  postcode); a second postcode of the same OCA city is a new row.
- Rows that match no dataset row, and OCA cities with the same sub-district and postcode
  as another (the first one is kept), are listed in `nirun_mig_address_review`;
  unmatched partners are left as they are.
- The partners' addresses as they were before the move are kept in
  `nirun_mig_partner_address`, for reconciliation.

Without the snapshot tables (a new database) the hooks do nothing.

## Dependencies

- `base_address_extended`

## Verification

- Tests: `tests/test_th_address.py` covers the data (counts, names, codes, provinces), a
  sub-district with two postcodes found by either postcode, the partner address split,
  other countries, and the migration hooks on a simulated OCA database.
