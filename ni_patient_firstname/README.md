# Patients - Firstname and Lastname (`ni_patient_firstname`)

> **Retired (decision D12, nirun-life/nirun#194).** Nirun retires the entire first-name stack: `l10n_th_ni_patient_firstname`,
> `ni_patient_firstname`, and the OCA module `partner_firstname`. None is ported to Nirun's 17.0, 18.0, or 19.0 stack. Patients
> use the single `res.partner.name` field; separate first and last names and surname searching are no longer available.
>
> Before upgrading from 16.0, snapshot `res_partner.firstname` and `lastname`, then uninstall the three modules in the order
> listed above. Follow the checks and snapshot procedure in nirun-life/nirun#211, step C.5.

Odoo 16.0 auto-installed addon that adapts the patient form to use split first-name and last-name fields from
`partner_firstname`.

## Purpose

`ni_patient_firstname` aligns Nirun patient entry with deployments that manage contact names as structured first and last names
instead of a single editable `name` field.

## Main Behavior

- `views/ni_patient_views.xml` makes the inherited `name` field read-only on the patient form.
- The same view adds `firstname` and `lastname` fields and requires at least one of them so the partner name can still be built
  correctly.
- The module is `auto_install=True`, so it activates automatically when both `ni_patient` and `partner_firstname` are present.

## Dependencies

- `ni_patient`
- `partner_firstname`

## Verification

- Re-check patient creation and editing to confirm first and last name entry updates the derived display name correctly.
- Confirm the module only activates in environments where `partner_firstname` is installed.
