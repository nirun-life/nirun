# Buddhist Calendar (`l10n_th_web_buddhist_calendar`)

## Purpose

Shows and accepts Buddhist Era (B.E.) years for users whose language is Thai (`th_TH`):
date and datetime fields in form, list and kanban views, the date picker, calendar
headers, grouped date labels, mail tracking values, QWeb (PDF reports) and mail
templates. Stored dates stay Gregorian (C.E.); users of any other language keep C.E.
years.

## Main Components

The conversion happens at one seam per direction (decision D17 on nirun-life/nirun#210),
not in copies of core methods.

- `static/src/core/l10n/buddhist_calendar.esm.js`
  - Service `l10n_th_web_buddhist_calendar` (after `localization`): for a Thai user,
    tags `localization.dateFormat` and `localization.dateTimeFormat` with an empty
    quoted literal `''`. Luxon prints and parses nothing for it, so a tagged format
    behaves exactly like the original one but can be recognised.
  - Output seam: `DateTime#toFormat` prints the B.E. year when the format is tagged.
    Every user-facing date goes through it (`formatDate`/`formatDateTime`, the field
    formatters, the date input, mail tracking values).
  - Input seam: `DateTime.fromFormat` turns the typed B.E. year back into C.E. before
    parsing when the format is tagged, and for the digits-only formats the web client
    derives when the user types no separator (`ddMMyyyy`).
- On 19.0 the date fields show dates in a locale format (`toLocaleString`, for example
  `29 ก.พ. 2503`) unless `numeric` is set. That path goes through `Intl`, whose Thai
  locale already uses the Buddhist calendar, so it needs no conversion. The numeric
  format, the date input and the picker still use the seams above.
- `static/src/core/datetime/datetime_picker.esm.js`: the date picker prints years with
  `DateTime#year`, not with a user format: B.E. years in its titles and in the year and
  decade views. Items keep their C.E. ranges.
- `static/src/views/calendar/calendar_controller.esm.js`: B.E. years in the calendar
  view headers (same reason).
- `models/buddhist_era.py`: `buddhist_era()` turns the year fields (`y`, `Y`, `u`) of
  the babel pattern into the B.E. year (unquoted), and the era (`G`) into พ.ศ., before
  babel formats the value: other fields, such as the time zone offset `Z`, are printed
  as the core prints them.
- `super()` overrides that open it around the core formatting (Thai only, from the
  locale):
  - `ir.qweb.field.date` / `ir.qweb.field.datetime` `value_to_html` (QWeb `t-field`, PDF
    reports);
  - `mail.render.mixin._render_eval_context`: `format_date` and `format_datetime` of
    mail templates (inline and QWeb), honouring their `lang_code` argument;
  - `base._web_read_group_groupby_formatter`: labels of date and datetime groups of
    `formatted_read_group` (range starts and domains stay C.E.).

No menu, model, view or security rule is added.

## Dependencies

- `web`
- `mail`

## Invariants and Hazards

- Never shift a date by 543 years (`plus({years: 543})`, `relativedelta(years=543)`):
  543 is not a multiple of 4, so 29 Feb of a leap year would become 28 Feb. Only the
  printed or typed year text changes.
- Values exchanged with the server (`serializeDate`, `serializeDateTime`, `toISO`, fixed
  formats like `yyyy-MM-dd`) are never tagged, so they stay C.E.
- A Thai user types B.E. years: `15/06/2568` is stored as 2025-06-15, and a typed `2025`
  means B.E. 2025 (C.E. 1482). ISO input (`2025-06-15`) and relative input (`+1d`) are
  not converted.
- Code that formats dates with its own fixed format (for example
  `toFormat("MMMM yyyy")`) still prints C.E. years.
- The luxon hooks are installed when the backend assets load; they do nothing until the
  service turned the conversion on.

## Verification

- `tests/test_buddhist_era.py`: QWeb date and datetime converters, mail template
  rendering (both engines), grouped labels and stored values, for `th_TH` and `en_US`.
- `tests/test_js.py` runs the Hoot suite `static/tests/buddhist_calendar.test.js`
  (display, typing, picker, list, kanban, mail tracking, serialization, `en_US` user).
