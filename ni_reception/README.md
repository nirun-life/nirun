# Reception (`ni_reception`)

Odoo 17.0 module that provides a reception workspace for patient check-in, quick
registration, vitals capture, and encounter creation.

## Purpose

`ni_reception` is the front-desk intake layer for Nirun. It combines demographic
capture, existing partner or patient lookup, triage details, coverage selection,
allergies, chronic conditions, and initial vital signs into one reception record that
can create or update a patient and open the encounter.

## Main Models

| Model          | Role                                                              |
| -------------- | ----------------------------------------------------------------- |
| `ni.reception` | Reception intake record that creates or updates patient/encounter |

## Workflow and Behavior

- `models/ni_reception.py` combines demographic fields, coverage selection, chronic
  condition codes, allergy codes, triage priority, and observation mixins for vital
  signs and blood group data.
- Selecting `partner_id` backfills the intake form from an existing contact and, when
  available, reuses the matching patient in the same company to avoid duplicate patient
  creation.
- `action_submit()` creates a new `ni.patient` when needed (with the ID number, mobile,
  phone and email typed at reception), creates the `ni.encounter`, then opens the
  encounter form as the next step in the workflow.
- For an existing patient, the allergies and chronic conditions picked at reception that
  the patient does not have yet are added to the patient. Other patient data is not
  changed.
- Allergies keep the category of their code (food, medication, ...). Chronic conditions
  are saved as problem list items.
- Once the encounter exists, "View encounter" (`action_view_encounter()`) only opens it;
  it does not write the reception values back over later changes.

## Views, Assets, and Security

- `views/ni_reception_views.xml` defines the reception intake UI.
- `views/ni_encounter_views.xml` hides the "New" button of the encounter list and
  kanban, so encounters start from reception.
- `static/src/views/register_views.esm.js` and `static/src/views/register_views.xml` add
  a "Reception" button to the encounter list and kanban for reception users
  (`ni_reception.group_user`). The list and kanban controllers are patched for
  `ni.encounter` instead of setting a `js_class` on the views, so `ni_patient_bulk` can
  add its button to the same views.
- `security/ni_reception_group.xml`, `security/ni_reception_rules.xml`, and
  `security/ir.model.access.csv` define reception access and record rules.

## Dependencies

- `partner_age`
- `partner_gender`
- `ni_patient`
- `ni_condition`
- `ni_allergy`
- `ni_observation`
- `ni_practitioner`
- `ni_coverage`

## Verification

- Re-check intake for both new and existing patients, including partner backfill and
  duplicate-prevention behavior.
- Confirm submitted receptions create or update the expected patient and encounter data,
  including selected allergies, conditions, coverage, and vital signs.
- Review the custom registration view after any frontend asset change.
- `tests/test_ni_reception.py` covers a new patient (contact fields, allergy category,
  problem list, encounter values), the manual encounter number, an existing patient
  getting new allergies and conditions, "View encounter" not overwriting the encounter,
  a reception-only user, and the default image. `tests/test_ni_reception_ui.py`
  (`HttpCase`) checks the button on the encounter list and kanban.
