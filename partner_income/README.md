# Partner - Income (`partner_income`)

## Purpose

Adds income tracking to contacts using monetary values paired with working-time units.

## Main Components

- `res.partner` extension Adds `income`, `income_currency_id`, `income_uom`, and helper
  `income_uom_categ`.
- Default income unit selection Chooses the reference unit from Odoo's working-time UoM
  category.

## Data and Views

- Seeds extra working-time units: `Weeks` (5 working days), `Months` (20.9) and `Years`
  (251).
- Partner form: adds `income` plus `/ income_uom` on the main contact form and nested
  child-contact form sections.
- The income unit field becomes required when income is set to `>= 1`.

## Dependencies

- `mail` (income changes are tracked)
- `uom`

## Notes

- The UI hides income fields for invoice, delivery, other, and private address records.
- Up to 16.0.0.1.0 the three units were inverted (1 week = 0.2 days); the 16.0.0.1.1
  migration corrects units that were not edited since.

## Verification

- Tests: `tests/test_partner_income.py` covers the default unit and the size of the
  three units.
- Manual: set an income on a contact and pick a unit.
