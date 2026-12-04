# NHSO Authen (`l10n_th_nhso_authen`)

## Purpose

Adds Thai NHSO authentication helpers to reception and encounter workflows. The module
can query the NHSO authen status service from a reception record, populate
patient/coverage/location values, and store the returned claim code on both reception
and encounter records.

## Main Components

- `ni.reception` extension Adds `claim_code`, makes `name` non-required, and provides
  `action_nhso_authen()`.
- `ni.encounter` extension Adds `claim_code` so the selected claim can remain visible
  after encounter creation.
- Post-init hook `setup_config_param` Seeds a base URL, request headers, and mock
  payload into `ir.config_parameter`.

## Views

- Reception form: hides the partner block and nationality field, adds an `Authen` button
  after `identification_id`, and shows `claim_code`.
- Encounter form: adds `claim_code` after coverage information.

## Dependencies

- `ni_reception`
- `ni_organization`
- `l10n_th_ni_coverage`

## Configuration (`ir.config_parameter`)

- `nhso_authen.base_url`: the NHSO server, production `https://pucws.nhso.go.th` by
  default; set `https://test.nhso.go.th` for the NHSO test server. Databases installed
  before 16.0.0.1.1 still have the old key `nsho_authen.base_url`, which is read too.
- `nhso_authen.header`: JSON request headers; the `User-Agent` is added on each request
  with the running Nirun and Odoo versions.
- `l10n_th_nhso_authen.test_env`: when set, nothing is sent to NHSO and
  `nhso_authen.mock_data` (or the built-in sample) is used as the answer.

## Notes

- The request has a 15 second timeout and sends the citizen ID as a query parameter; the
  URL is never logged.
- Claim-code extraction only keeps histories that match the reception date, fixed
  service code `PG0150001`, and the company's `identifier` (its HCODE).

## Verification

- Tests: `tests/test_nhso_authen.py` mocks `requests` (no network): a successful answer,
  the production and test server URLs, an answer without a known coverage code, "not
  authenticated", a network error and test mode.
- Manual (test mode only): set `l10n_th_nhso_authen.test_env`, press **Authen** on a
  reception and check name, gender, coverage and claim code.
