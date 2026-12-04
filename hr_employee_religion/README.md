# HR Employee Religion (`hr_employee_religion`)

## Purpose

Adds religion tracking to employee records by linking employees to the shared
`res.religion` master data model.

## Main Components

- `hr.employee` and `hr.employee.public` extensions Add
  `religion_id = fields.Many2one("res.religion")`.

## Views

- Employee form: inserts `religion_id` before `sex` (Gender) on `hr.view_employee_form`.

## Dependencies

- `hr`
- `partner_religion`

## Notes

- The module relies on `partner_religion` to provide the `res.religion` model and any
  shared master data or UI behavior around that relation.

## Verification

- Tests: `tests/test_employee_religion.py` covers the field on the employee and the
  public employee.
- Manual: pick a religion on an employee and open the employee as a user without HR
  rights.
