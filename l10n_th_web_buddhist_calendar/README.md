# Buddhist Calendar (`l10n_th_web_buddhist_calendar`)

## Purpose

Converts Thai date and datetime presentation from Gregorian years to Buddhist Era (B.E.) across web widgets, grouped list
labels, QWeb formatting, mail rendering, and mail tracking output.

## Main Components

- Backend assets Replaces Odoo's bundled `jquery-ui.js` and `tempusdominus.js`, and loads custom date/calendar widget patches
  for calendar, list, kanban, date, and datetime views.
- QWeb converters Extends `ir.qweb.field.date` and `ir.qweb.field.datetime` (`super()`) to show B.E. years for `th_TH`.
- Mail rendering Overrides the mail template `format_date`/`format_datetime` helpers for Thai locale output.
- Mail tracking The server sends tracked dates in C.E.; the `TrackingValueItem.formattedValue` patch shows the B.E. year in the
  chatter.
- Read-group patch Replaces `BaseModel._read_group_format_result` globally so grouped date labels show B.E. years for `th_TH`.

## Dependencies

- `web`
- `mail`

## Notes

- This module uses global monkey patches on core Odoo classes and mail helpers, so its behavior applies repo-wide once
  installed. It also wraps `babel.dates.format_date` and `format_datetime`; the wrappers change nothing outside
  `buddhist_era()`.
- The year conversion is presentation-focused. Stored dates remain Gregorian.
- Python code converts only the year fields of the babel pattern (`models/buddhist_era.py`, `buddhist_era()`): `y`, `Y` and `u`
  become the B.E. year (unquoted) and the era `G` becomes พ.ศ. before babel formats the value, so other fields, such as the time
  zone offset `Z`, print as in the core. Never shift the date itself (`date + relativedelta(years=543)`): 543 is not a multiple
  of 4, so 29 Feb of a leap year would become 28 Feb, and a datetime moved 543 years ahead gets a different time zone offset.
