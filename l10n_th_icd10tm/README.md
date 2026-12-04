# ICD-10-TM (`l10n_th_icd10tm`)

## Purpose

Thai localization module that adds the ICD-10-TM coding system to Nirun condition
management. It extends `ni.condition` with Thai diagnosis chapters, blocks, code search
helpers, and encounter diagnosis-role data aligned to the seeded ICD-10-TM system.

## Main Components

- `ni.condition.chapter` Stores ICD-10-TM chapters as `ni.coding` records and exposes
  `block_ids`.
- `ni.condition.block` Stores chapter blocks with parent/child hierarchy support through
  `_parent_store`.
- `ni.condition.code` extension Adds `chapter_id`, `block_id`, `type`, and indexed
  `code_simplify` for dotless code lookup.

## Data and Views

- Seeds `ni.coding.system` record `ICD-10-TM`.
- Loads the chapters and blocks from XML and the 41,371 ICD-10-TM codes from
  `data/ni_condition_code.csv` (see Notes).
- Replaces the default encounter diagnosis-role setup by deactivating the base roles and
  creating ICD-10-TM-oriented roles such as `PDx`, `SDx`, `Comorbidity`, `Complication`,
  `Other`, and `External Cause`.
- Adds standalone menus and form/list/search views for chapters and blocks.
- Extends condition-code search, form, and list views with chapter/block grouping and
  code/header type handling.

## Dependencies

- `ni_condition`

## Notes

- Name search: a single word matches the name, the code or the code without dots (`A000`
  finds `A00.0`); several words must all be in the name.
- The codes are loaded once, at install (`post_init_hook`) and by the 17.0 migration on
  a database that had the module, not as a `data` file, which would be read again on
  every update. Codes the database has are kept: a code with this module's XML ID is
  left as it is, an ICD-10-TM code with the same code but no XML ID gets the XML ID, and
  only the missing codes are created (`hooks.py`). Up to 16.0 the codes were not loaded.
- The code names in the CSV are English; the Thai names come from `i18n/th.po`, which
  the loader applies to the new codes.

## Verification

- Tests: `tests/test_condition_code.py` covers the dotless code, name search by code and
  by words, the chapter and block links, and the block recursion check;
  `tests/test_load_codes.py` covers the loaded list, a second load, and codes that exist
  without the XML ID or are missing.
- Manual: type a diagnosis code with and without the dot in a condition's code field.
