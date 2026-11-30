# Medication (`ni_medication`)

Odoo 19.0 module that manages medication definitions, dosage structures, medication
requests, statements, dispensing, and suggestion helpers for Nirun. It ties medication
workflows to patient, condition, practitioner, and timing data so prescribing stays
structured and reusable.

## Purpose

`ni_medication` is the main prescribing and medication-tracking module in the
repository. It combines master medication records with reusable dosage logic and
patient-linked medication workflows, including request, dispense, statement, and
suggestion flows.

## Main Models

| Model                                                                                                | Role                                                                                 |
| ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `ni.medication`                                                                                      | Master medication record, `_inherits` `product.template`                             |
| `ni.medication.abstract`                                                                             | Shared medication line behavior built on dosage data                                 |
| `ni.medication.dosage`                                                                               | Core dosage structure, `_inherit` `ni.timing.mixin`                                  |
| `ni.medication.request`                                                                              | Requested/prescribed medication workflow                                             |
| `ni.medication.statement`                                                                            | Recorded medication usage workflow                                                   |
| `ni.medication.dispense`                                                                             | Dispensing workflow                                                                  |
| `ni.medication.suggest` and `ni.medication.suggest.line`                                             | Suggestion catalog and line items                                                    |
| `ni.medication.ingredient`                                                                           | Ingredient composition lines                                                         |
| `ni.medication.form`, `ni.medication.unit`, `ni.medication.admin.location`, `ni.medication.dosage.*` | Supporting vocabularies for route, method, period, meal timing, and related metadata |

## Data, Views, and Reports

- `data/product_category_data.xml`, `data/uom_uom_data.xml`, and the
  `data/ni_medication_*` files seed medication vocabularies and dosage metadata.
- `views/ni_medication_views.xml`, `views/ni_medication_request_views.xml`,
  `views/ni_medication_statement_views.xml`, and
  `views/ni_medication_dispense_views.xml` provide the core workflows.
- `views/ni_medication_dosage*.xml`, `views/ni_medication_form_views.xml`, and related
  dictionary views expose the supporting dosage structures.
- `wizard/ni_medication_suggest_wizard.py` and
  `wizard/ni_medication_suggest_wizard_views.xml` support guided suggestion flows.
- `reports/medication_label_report.xml` and `reports/medication_label_template.xml`
  provide medication label output.

## Security and Dependencies

- `security/ni_medication_group.xml` defines medication access groups.
- `security/ni_medication_rules.xml` and `security/ir.model.access.csv` control
  visibility and permissions.
- Units of measure (19.0): every unit in `data/uom_uom_data.xml` keeps its 16.0-18.0
  xmlid and is defined relative to the reference unit of its old category (unit, kg,
  litre, m²) with `relative_factor = 1 / factor`.
  `migrations/19.0.1.0.0/post-migration.py` converts existing databases after
  OpenUpgrade.
- Access groups (19.0) belong to the "Medications" privilege
  (`res_groups_privilege_medication`).
- The module depends on `ni_body_site`, `ni_timing`, `ni_patient`, `ni_condition`,
  `ni_practitioner`, `product`, and `uom_alias`.

## Shared Dosage Form Fields

- The dosage fields of the dosage, request, dispense, statement, and suggest line forms
  are spliced in at view-load time by `ni.medication.dosage.fields.mixin` from the donor
  views' raw `arch` (`ni_medication_dosage_view_form`,
  `ni_medication_request_view_form`).
- Inheriting a donor view (e.g. an xpath adding a field to the dosage form) therefore
  only affects the donor form, not the other four, and the empty placeholders in the
  other forms cannot be targeted by xpath.
- Donor views must be read with `sudo()`: `_get_view` runs as the requesting user on a
  view-cache miss, and only `base.group_system` can read `ir.ui.view`.

## Verification

- Re-check medication request, statement, dispense, and dosage flows after changing
  timing inheritance, vocabulary models, or wizard behavior.
- `tests/test_ni_medication_flow.py` covers dispense create, request `copy_data` and the
  dispense pre-fill, the statement action, counts with the user's rights, name search,
  and the mL/mcL, mg/mcg and m²/cm² conversions.
- `tests/test_ni_medication_display_name.py` covers the display names of ingredient,
  dosage (with `show_text` / `show_additional`) and statement (with `show_patient`).
- `tests/test_uom.py` checks the 19.0 units: reference unit, relative factor and dose
  conversions.
