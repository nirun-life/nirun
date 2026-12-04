# Partner Line ID (`partner_line`)

## Purpose

Adds a LINE contact identifier to partner records.

## Main Components

- `res.partner` extension Adds `line = fields.Char("LINE ID")`.
- SQL constraint Enforces uniqueness of non-null LINE IDs through `line_uniq`.

## Views

- Partner form: inserts `line` after `website`.

## Dependencies

- `base`

## Notes

- Up to 16.0.0.1.0 the module depended on `hr`, which it does not use.

## Verification

- Tests: `tests/test_partner_line.py` covers the uniqueness of the LINE ID.
- Manual: enter the same LINE ID on two contacts.
