# No Multi-Company Active (`web_company_single_active`)

## Purpose

Prevents users from actively toggling more than one company at a time in the backend
company switcher UI.

## Assets

- Loads `static/src/scss/main.scss` into `web.assets_backend`.
- Hides `.toggle_company` inside the switch-company menu and adjusts the adjacent login
  entry height.

## Dependencies

- `web`

## Notes

- This module is CSS-only. It changes the backend company-switcher presentation without
  adding Python models or views.

## Verification

- Tests: `tests/test_assets.py` covers the backend bundle: it compiles and hides the
  multi-company checkbox.
- Manual: open the company switcher as a user with several companies: one company at a
  time, no checkboxes.
