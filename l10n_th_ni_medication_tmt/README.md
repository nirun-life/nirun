# Medication - TMT (`l10n_th_ni_medication_tmt`)

## Purpose

Adds Thai Medicines Terminology (TMT) coding-system records and lightweight medication
parsing behavior for TMT GPU items. It is a localization layer for `ni_medication`, not
a full importer.

## Main Components

- `ni.medication` extension Adds direct `code` and `system_id` fields.
- GPU name processing `_process_name()` and `_process_gpu_name()` derive
  numerator/denominator dosage fields from medication names ending with `(GPU)`.
- Unit lookup `_search_unit()` reuses matching `uom.uom` records by `name` or `alias`,
  or creates one in the generic unit category.

## Data

- Seeds `ni.coding.system` records for `TMT | TPU` and `TMT | GPU`.

## Dependencies

- `ni_medication`

## Notes

- `_check_system()` puts a medication whose name ends with `(GPU)` on the GPU coding
  system. The name is stored on the product template, so creating a medication does not
  run it; it runs when `system_id` is written. Nothing calls `_process_name()` yet.
- A unit is found by its whole name or alias, ignoring case (`g` does not find `mg`).

## Verification

- Tests: `tests/test_tmt.py` covers the GPU system, the strength parsed from a GPU name,
  a name without a number, the unit lookup and a created unit.
- The repository contains a `wizard` package directory, but no import wizard source file
  is currently shipped with the module.
