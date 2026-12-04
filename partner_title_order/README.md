# Partner - Title Order (`partner_title_order`)

> **Retired (decision D15, nirun-life/nirun#207).** This module is not ported to 17.0, 18.0 or 19.0. Partner titles then sort by
> name (`ni_partner_title`, D3), so a curated title order is dropped with the `sequence` column. It is uninstalled at the 19.0
> cutover (nirun-life/nirun#211). Check on production before the cutover that `res_partner_title.sequence` was not curated; if
> it was, D15 is re-opened to fold the order into `ni_partner_title`.

## Purpose

Adds explicit sequence ordering to partner titles.

## Main Components

- `res.partner.title` extension Adds required integer `sequence` and changes `_order` to `sequence`.
- Default sequencing New titles default to the next sequence after the current highest record.

## Views

- Partner-title tree: adds a drag handle for `sequence` before `name`.

## Dependencies

- `base`

## Notes

- This module changes ordering behavior but does not add new menus or security rules.
