# ICD-9-CM Procedure Classification (`l10n_th_icd9cm`)

## Purpose

Thai localization module that adds ICD-9-CM procedure coding support on top of
`ni_procedure`. It introduces procedure chapters, improves code lookup, and ships
ICD-9-CM master data under a dedicated coding system record.

## Main Components

- `ni.procedure.chapter` New coding model used to organize ICD-9-CM procedures into
  chapters.
- `ni.procedure.code` extension Adds `chapter_id`, indexed `code_simplify`, and a
  uniqueness constraint on `(system_id, code, name)`.

## Data and Views

- Seeds `ni.coding.system` record `ICD-9-CM`.
- Loads the procedure chapters from XML and the 16,861 ICD-9-CM codes from
  `data/ni_procedure_code.csv` (see Notes).
- Adds chapter action/menu plus chapter form, tree, and search views.
- Extends procedure-code views with chapter grouping, search-panel filtering, and
  dotless code lookup.

## Dependencies

- `ni_procedure`

## Notes

- Name search: a single word matches the name, the code or the code without dots (`0102`
  finds `01.02`); several words must all be in the name.
- The codes are loaded once, at install (`post_init_hook`) and by the 17.0 migration on
  a database that had the module, not as a `data` file, which would be read again on
  every update. Codes the database has are kept: a code with this module's XML ID is
  left as it is, a code with the same code and name but no XML ID gets the XML ID, and
  only the missing codes are created (`hooks.py`). Up to 16.0 the codes were demo data.
- The code names have no Thai translation; `i18n/th.po` holds the other terms.

## Verification

- Tests: `tests/test_procedure_code.py` covers the dotless code, name search by code and
  by words, two names under one code, and the chapter display name;
  `tests/test_load_codes.py` covers the loaded list, a second load, and codes that exist
  without the XML ID or are missing.
- Manual: type a procedure code with and without the dot in a procedure's code field.
