# Base Location Partner Private Form (`base_location_private_form`)

> **Retired (decision D15, nirun-life/nirun#207).** This module is not ported to 17.0, 18.0 or 19.0. The private address form it
> extends and the `private` partner type are removed in 17.0 (D2), and OCA `base_location` is replaced by `l10n_th_base_address`
> (D13). It is uninstalled before the 16→17 step of the cutover (nirun-life/nirun#211).

## Purpose

Extends Odoo's private partner form from `base_location` so private/contact records can use the `zip_id` location-completion
widget.

## Views

- Inherits `base.res_partner_view_form_private`.
- Inserts `zip_id` before `city` with `no_open` and `no_create` options.
- Keeps the field readonly for child contact addresses when `type = contact` and `parent_id` is set.

## Dependencies

- `base`
- `base_location`

## Notes

- This module only changes the private partner form layout. It does not add models, fields, or security rules.
