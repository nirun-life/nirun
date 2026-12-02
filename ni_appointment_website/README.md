# Appointment Website (`ni_appointment_website`)

Odoo 19.0 module that adds a public-facing website search and booking flow on top of the
Nirun appointment module.

## Purpose

`ni_appointment_website` lets website users find a provider organization, choose an
appointment slot, and create an `ni.appointment` from the frontend. It complements the
backend and portal flows in `ni_appointment` with a clinic-search and booking entry
point.

## Main Components

| Component                                               | Role                                                                             |
| ------------------------------------------------------- | -------------------------------------------------------------------------------- |
| `controller/main.py`                                    | Website routes for provider search, booking form, submit, and availability check |
| `views/ni_appointment_template.xml`                     | Company search and booking templates                                             |
| `static/src/interactions/appointment_slot_count.esm.js` | Frontend availability counter for practitioner/date/time                         |

## Workflow and Behavior

- `/appointment` shows a provider search page and redirects directly to the booking form
  when only one company exists.
- `/appointment/form` renders the booking form for an authenticated website user and
  loads departments and practitioners for the selected company.
- `/appointment/submit` creates or reuses a patient record, rounds requested time to
  30-minute slots, creates an `ni.appointment`, activates it to populate attendees, and
  then resets the state back to draft before redirecting to the portal detail page.
- `appointment_check()` returns the number of overlapping draft or active appointments
  for the selected practitioner and slot. It is public, so it counts with sudo and
  returns only the number.

## Data, Views, and Assets

- `data/website_data.xml` configures website-side data needed by the booking flow.
- `views/ni_appointment_template.xml` defines both the provider search page and the
  booking form.
- `static/src/interactions/appointment_slot_count.esm.js` calls `/appointment/check`
  whenever practitioner, date, and time are all selected.

## 19.0 notes

- The slot counter is a public Interaction (`public.interactions` registry) instead of a
  jQuery script.
- `res.company` has no `mobile` in 19.0: the booking page shows the company partner's
  mobile from `ni_partner_mobile`.

## Dependencies

- `ni_appointment`
- `website`
- `partner_location`
- `ni_partner_mobile` (the `mobile` field of patients, partners and the company partner)

## Verification

- Re-check the full website booking flow, including provider search, patient reuse or
  creation, and redirect to the appointment detail page.
- Confirm the availability counter updates correctly for practitioner and time changes.
- `/appointment/submit` only accepts POST with the CSRF token of the form.
- Booking for someone else links an existing patient only when the signed-in user is
  recorded as a related person of that patient (`ni_related_person`), of any
  relationship type, with a relationship in effect at the time of booking (Since /
  Until, compared by date or by date and time following the relationship's Period mode),
  and only when exactly one such patient matches the name and phone. A match the user is
  not related to, several matches, or a matching contact link nothing: the form asks the
  user to have the clinic record them as a related person. When nobody matches, a new
  contact and patient are registered.
- `tests/test_appointment_website.py` (`HttpCase`) covers the booking form, booking for
  yourself, finding a cared-for patient by phone, registering a new one, and the slot
  count.
