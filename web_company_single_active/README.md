# No Multi-Company Active (`web_company_single_active`)

## Purpose

Prevents users from actively toggling more than one company at a time in the backend
company switcher UI.

## Assets

- Loads `static/src/scss/main.scss` and `static/src/js/company_selector.esm.js` into
  `web.assets_backend`.
- Hides the checkboxes (`role="menuitemcheckbox"`, including **Select all**) of the
  switch-company menu, so a user works in one company at a time.
- Patches `CompanySelector` so that clicking a company name in the switcher ("log into")
  makes it the only active company. Upstream also activates its branches and, when
  several companies are active, keeps the others.

## Dependencies

- `web`

## Notes

- No Python models or views: a stylesheet and one JS patch of the company switcher.
- Upgrade (16.0 → 17.0+): in 16.0 the stylesheet was enough, since logging into a
  company there kept only that company. From 17.0, logging into a company also activates
  its branches, so the JS patch is needed to keep one active company.
- Only the switcher is changed. Other ways to set several companies (for example a
  `cids` URL with several ids) still work until the user logs into a company.

## Verification

- Tests: `tests/test_assets.py` covers the backend bundle: it compiles and hides the
  multi-company checkbox.
- Tests: `static/tests/company_selector.test.js` (Hoot, run by `tests/test_js.py`)
  covers logging into a company with branches, into a branch, into a company without
  branches, and from several active companies: only that company is active after the
  switch.
- Manual: open the company switcher as a user with several companies, including a parent
  company with branches: one company at a time, no checkboxes; logging into the parent
  activates only the parent.
