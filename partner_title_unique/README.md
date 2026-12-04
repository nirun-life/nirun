# Partner - Title Unique (`partner_title_unique`)

> **Retired (decision D15, nirun-life/nirun#207).** This module is not ported to 17.0, 18.0 or 19.0. The unique title name
> constraint is dropped. It is uninstalled at the 19.0 cutover (nirun-life/nirun#211).

## Purpose

Prevents duplicate partner-title names.

## Main Components

- `res.partner.title` extension Adds SQL constraint `name_unique` on `name`.

## Dependencies

- `base`

## Notes

- The module has no views or data files. Its only behavior is the uniqueness constraint and validation message.
