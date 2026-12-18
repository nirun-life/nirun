# Procedure (`ni_procedure`)

Odoo 16.0 module that implements structured clinical procedures for Nirun. It tracks performed procedures, their categories and
outcomes, and exposes them in patient and encounter contexts for the shared clinical timeline.

## Purpose

`ni_procedure` covers completed interventions such as surgeries or other clinical procedures. It builds on the patient workflow
foundation so performed procedures can be recorded with consistent coding, outcomes, and encounter linkage.

## Main Models

| Model                   | Role                             |
| ----------------------- | -------------------------------- |
| `ni.procedure`          | Core procedure record            |
| `ni.procedure.code`     | Procedure terminology dictionary |
| `ni.procedure.category` | Procedure category vocabulary    |
| `ni.procedure.outcome`  | Procedure outcome vocabulary     |

## Performer API

- `performer_ref` is a required, stored, indexed reference. Ordinary procedures default to the current user's employee. Users
  without an employee must select a performer. For self-performance, explicitly reference the procedure's own patient.

```python
values = {"patient_id": patient.id, "code_id": procedure_code.id}
values["performer_ref"] = f"ni.patient,{patient.id}"
procedure = env["ni.procedure"].create(values)
```

- Pass a string such as `hr.employee,42` or `ni.patient,17` to `create` and `write`. Creation rejects recordsets because Odoo 16
  can store their Python representation, which breaks reference searches. Changing the patient alone on a self-performed
  procedure is rejected. Integrations own any additional eligibility rules.
- Search by reference string, for example `[("performer_ref", "=", f"hr.employee,{employee.id}")]`. The form selects the
  performer type and record. The Self-performed filter replaces the employee-only search panel entry.

## Data and Views

- `data/ir_sequence_data.xml` provides procedure sequencing support.
- `data/ni_procedure_category_data.xml` and `data/ni_procedure_outcome_data.xml` seed the supporting vocabularies.
- `views/ni_procedure_views.xml`, `views/ni_procedure_code_views.xml`, `views/ni_procedure_category_views.xml`, and
  `views/ni_procedure_outcome_views.xml` provide the main UI.
- `views/ni_encounter_views.xml` exposes procedures from the encounter form.

## Security and Dependencies

- `security/ni_procedure_group.xml` defines procedure access groups.
- `security/ni_procedure_security.xml` and `security/ir.model.access.csv` control permissions and record visibility.
- Viewers can read, users can create and edit, and managers can delete within allowed companies. Self-performance grants no
  patient login or additional access rights.
- `hr.employee` blocks deletion of referenced employees. The check uses elevated read access across companies, including
  archived records, because references have no foreign key. Archive these employees instead.
- The module depends on `ni_patient`, `hr` and `mail`.

## Verification

- `tests/test_ni_procedure.py` covers employee defaults, self-performance, reference searches, form edits and access.
- Re-check encounter procedure flows and terminology views after changing coded fields, permissions, or sequence behavior.
