# HR Employee Line ID (`hr_employee_line`)

## Purpose

Adds a LINE contact field to the shared employee base model and exposes it on the
employee form.

## Main Components

- `hr.employee` and `hr.employee.public` extensions Add `line = fields.Char("LINE ID")`.

## Views

- Employee form: inserts `line` immediately after `work_email` on
  `hr.view_employee_form`.

## Dependencies

- `hr`

## Notes

- The field is on `hr.employee` and on `hr.employee.public`, so it is available to both
  employee records and any related models inheriting that shared base structure.

## Verification

- Tests: `tests/test_employee_line.py` covers the field on the employee and the public
  employee.
- Manual: fill in the LINE ID on an employee and open the employee as a user without HR
  rights.
