# Reception (Thai Localization) (`l10n_th_ni_reception`)

## Purpose

Thai localization for reception intake. The module adds the Thai address lookup and a
single coverage in use to `ni.reception`, then passes them to the patient and the
encounter.

## Main Components

- `ni.reception` extension: `city_id` from the Thai sub-district list of
  `l10n_th_base_address` (one row per sub-district and postcode); picking it fills the
  sub-district (`street2`), district (`city`), postcode and province. Without a city, a
  typed address is kept as it is.
- `coverage_type_id`: the coverage in use, the first of `coverage_type_ids` unless the
  user picks another one, which is kept while it is still in the list. The form shows
  only `coverage_type_id`, so submitting adds it to the patient's coverage when it is
  missing.
- Submitting passes `city_id` to the patient and `coverage_type_id` to the encounter.

## Views

- Reception form: one **Search for Address** field (`city_id`) instead of the free-text
  address widgets; a single `coverage_type_id` instead of the `coverage_type_ids`
  widget.

## Dependencies

- `ni_reception`
- `l10n_th_ni_patient_address`
- `l10n_th_ni_coverage`

## Notes

- The module is `auto_install=True`, so Odoo installs it automatically once all
  dependencies are present.
- Until 16.0 the address came from OCA `l10n_th_base_location` (`zip_id` and copies of
  its partner logic). From 17.0 it is `city_id` on core `res.city` (D13 on
  nirun-life/nirun#202). A reception keeps its `city_id`; the OCA city row it points to
  is kept and updated by `l10n_th_base_address`.

## Verification

- Tests: `tests/test_th_reception.py` covers the address from the city, a typed address
  without a city, the coverage in use (first, picked, none) and submitting to the
  patient and encounter.
- Manual: search an address on a reception, pick a coverage, submit, and check the
  patient's address and the encounter's coverage.
