#  Copyright (c) 2026 NSTDA
"""Sample data for the Phase 3 data migration check (nirun-life/nirun#201).

Adds, on top of ``migration_sample_data_p1.py`` and ``migration_sample_data_p2.py``,
records that cover the known data risks of the Phase 3 modules on the
16.0 -> 19.0 upgrade:

- patients with an estimated birth date and a unique identification ID; one
  retrospective survey answer with a back-dated ``create_date``;
- flags (active, inactive, entered-in-error, from a recommendation and from an
  automatic rule) and recommendations in each state;
- goals with fixed, ratio and coded targets in several states;
- devices held by an employee with a user, by an employee with only a home
  address (D11: ``address_home_id`` is gone at 17.0) and by a partner, with
  borrow, return and transfer requests, repairs, a disposal, a lost device and
  usage logs;
- medications with Nirun units (count units, mg, mL, mcg, cm2) and a
  user-created "bigger" unit (D4: OpenUpgrade 19 rebuilds the factors),
  requests with a schedule, dispenses, statements and suggestions;
- appointments with their calendar events (draft, active, cancelled, revoked,
  a follow-up of an encounter) and partners with a latitude and longitude;
- receptions submitted with a title and a mobile, bulk encounters, and
  encounter ratings, one of them only with an access token (``/rate/<token>``);
- care plans from a template (draft, active, completed, revoked), with goals,
  service and medication requests;
- users in the reception and medication groups.

Run once, through the Odoo shell, on the Phase 2 sample database with the
Phase 3 modules installed, after ``migration_sample_data_p2.py``:

    odoo-bin -c odoo16.conf -d nirun_p3 --without-demo=all --stop-after-init \
        -i ni_patient_birthdate_est,ni_patient_no_chatter,ni_patient_unique,\
survey_retrospective,ni_flag,ni_goal,ni_device,ni_medication,partner_location,\
ni_appointment,ni_appointment_website,ni_reception,ni_patient_bulk,\
ni_patient_rating,ni_careplan,ni_patient_summary_report
    odoo-bin shell -c odoo16.conf -d nirun_p3 --no-http \
        < .tools/migration_sample_data_p3.py

All names, numbers and dates are made up; the script holds no personal data.
"""

# pylint: disable=print-used
import sys
from datetime import date, datetime, timedelta

# 'env' is injected by the Odoo shell via exec() — pull it from globals so
# static analysis tools see it as a defined name.
env = globals().get("env")
if env is None:
    print(
        "ERROR: run via  python odoo-bin shell -c odoo.conf -d <db> --no-http"
        " < .tools/migration_sample_data_p3.py",
        file=sys.stderr,
    )
    sys.exit(1)

MARKER = "nirun.migration_sample_data_p3"
params = env["ir.config_parameter"].sudo()
if params.get_param(MARKER):
    print("ERROR: sample data already loaded in this database", file=sys.stderr)
    sys.exit(1)
if not params.get_param("nirun.migration_sample_data_p2"):
    print("ERROR: run migration_sample_data_p2.py first", file=sys.stderr)
    sys.exit(1)

env = env(context=dict(env.context, tracking_disable=True, lang="en_US"), su=True)
ref = env.ref

# Same fixed dates as the Phase 1 and 2 scripts.
BASE = datetime(2025, 6, 2, 9, 0)


def day(n, hour=9, minute=0):
    return BASE.replace(hour=hour, minute=minute) + timedelta(days=n)


company = env.company
patients = env["ni.patient"].search([("identifier", "like", "SAMPLE-")], order="id")
encounters = (
    env["ni.encounter"]
    .with_context(active_test=False)
    .search([("patient_id", "in", patients.ids)], order="id")
)
open_encounters = encounters.filtered(lambda e: e.state == "in-progress")
finished = encounters.filtered(lambda e: e.state == "finished")
staff = env["hr.employee"].search([("name", "like", "Sample Staff")], order="id")
visiting = env["hr.employee"].search(
    [("name", "like", "Sample Visiting Staff")], order="id"
)
enc_class = ref("ni_patient.class_AMB")
assert len(patients) == 8 and open_encounters and finished, "Phase 1 data not found"
assert staff.filtered("user_id") and visiting, "Phase 1/2 employees not found"
holder_with_user = staff.filtered("user_id")[0]
holder_home_only = visiting[0]  # home address, no user, no work contact (D11)

# ----------------------------------------------------------------- patients (P3-1)

for index, patient in enumerate(patients, start=1):
    patient.identification_id = f"9{index:012d}"
patients[0].write({"birthdate": date(1950, 1, 1), "birthdate_estimate": True})
patients[1].write({"birthdate": date(1962, 7, 1), "birthdate_estimate": True})

# A retrospective answer: the wizard writes the survey date into create_date.
survey = env["survey.survey"].create(
    {"title": "Sample Retrospective Survey", "subject_type": "res.partner"}
)
env["survey.question"].create(
    {
        "survey_id": survey.id,
        "title": "Sample retrospective question",
        "question_type": "text_box",
    }
)
env["survey.subject.wizard"].create(
    {
        "survey_id": survey.id,
        "subject_res_partner": patients[2].partner_id.id,
        "retrospective": True,
        "survey_date": day(-30, 14),
    }
).action_survey()
env["survey.subject.wizard"].create(
    {"survey_id": survey.id, "subject_res_partner": patients[3].partner_id.id}
).action_survey()

# -------------------------------------------------------------------- flags (P3-2)

flag_fall = ref("ni_flag.code_fall")
flag_latex = ref("ni_flag.code_latex")
flag_dnr = ref("ni_flag.code_dnr")
flag_isolation = ref("ni_flag.code_isolation")
Flag = env["ni.flag"]
Flag.create(
    [
        {
            "patient_id": patients[0].id,
            "code_id": flag_latex.id,
            "status": "active",
            "period_start": day(0),
            "note": "Sample active flag",
        },
        {
            "patient_id": patients[1].id,
            "encounter_id": encounters.filtered(lambda e: e.patient_id == patients[1])[
                :1
            ].id,
            "code_id": flag_dnr.id,
            "status": "inactive",
            "period_start": day(1),
            "period_end": day(5),
        },
        {
            "patient_id": patients[2].id,
            "code_id": flag_isolation.id,
            "status": "entered-in-error",
            "period_mode": "date",
            "period_start_date": date(2025, 6, 3),
        },
    ]
)
fall_type = env["ni.observation.type"].create(
    {
        "name": "Sample Fall Score",
        "code": "SAMPLE-FALL",
        "value_type": "float",
        "min": 0,
        "max": 50,
    }
)
high_fall = env["ni.observation.interpretation"].create(
    {
        "name": "Sample High Fall Risk",
        "code": "SAMPLE-HIGH-FALL",
        "display_class": "danger",
        "is_problem": True,
    }
)
env["ni.observation.reference.range"].create(
    {
        "type_id": fall_type.id,
        "low": 10.0,
        "high": 50.0,
        "interpretation_id": high_fall.id,
    }
)
env["ni.flag.recommendation.rule"].create(
    {
        "name": "Sample high fall score recommends fall risk",
        "observation_type_id": fall_type.id,
        "interpretation_id": high_fall.id,
        "flag_code_id": flag_fall.id,
        "scope": "encounter",
        "mode": "recommend",
    }
)
for index, enc in enumerate(open_encounters[:3]):
    env["ni.observation"].create(
        {
            "patient_id": enc.patient_id.id,
            "encounter_id": enc.id,
            "type_id": fall_type.id,
            "occurrence": day(2, 10 + index),
            "value_float": 20.0 + index,
        }
    )
recommendations = env["ni.flag.recommendation"].search([], order="id")
assert len(recommendations) >= 3, "flag recommendations not created"
recommendations[0].action_accept()
recommendations[1].action_dismiss()
# The last one stays pending.

# A second rule applies the flag on its own (origin auto_rule).
env["ni.flag.recommendation.rule"].create(
    {
        "name": "Sample high fall score flags the patient",
        "observation_type_id": fall_type.id,
        "interpretation_id": high_fall.id,
        "flag_code_id": flag_fall.id,
        "scope": "patient",
        "mode": "auto_apply",
    }
)
env["ni.observation"].create(
    {
        "patient_id": patients[4].id,
        "type_id": fall_type.id,
        "occurrence": day(3, 9),
        "value_float": 30.0,
    }
)

# -------------------------------------------------------------------- goals (P3-2)

bp_type = env["ni.observation.type"].search(
    [("code", "!=", False)], limit=1, order="id"
)
ratio_type = env["ni.observation.type"].create(
    {
        "name": "Sample Waist Hip Ratio",
        "code": "SAMPLE-WHR",
        "value_type": "float",
        "min": 0,
        "max": 3,
    }
)
coded_type = env["ni.observation.type"].search(
    [("value_type", "=", "code_id")], limit=1, order="id"
)
goal_category = env["ni.goal.category"].create({"name": "Sample Goal Category"})
condition_codes = env["ni.condition.code"].search([], limit=2, order="id")
goal_fix, goal_ratio = env["ni.goal.code"].create(
    [
        {
            "name": "Sample keep the value in range",
            "category_id": goal_category.id,
            "observation_type_id": bp_type.id,
            "target_type": "fix",
            "target_fix_min": 90,
            "target_fix_max": 130,
            "condition_code_ids": [(6, 0, condition_codes[:1].ids)],
        },
        {
            "name": "Sample lower the ratio",
            "category_id": goal_category.id,
            "observation_type_id": ratio_type.id,
            "target_type": "ratio",
            "target_ratio_min": 0.8,
            "target_ratio_max": 0.95,
        },
    ]
)
goal_codes = goal_fix | goal_ratio
if coded_type:
    goal_codes |= env["ni.goal.code"].create(
        {
            "name": "Sample coded target",
            "category_id": goal_category.id,
            "observation_type_id": coded_type.id,
            "target_code_operator": "in",
            "target_code_ids": [(6, 0, coded_type.value_code_ids[:1].ids)],
        }
    )
achievements = env["ni.goal.achievement"].search([], order="id")
goal_states = {
    code: env["ni.goal.state"].search([("code", "=", code)], limit=1)
    for code in ("proposed", "active", "on-hold", "completed", "cancelled")
}
for index, (code, state) in enumerate(goal_states.items()):
    patient = patients[index]
    goal_code = goal_codes[index % len(goal_codes)]
    vals = {
        "name": f"Sample goal {index + 1}",
        "patient_id": patient.id,
        "code_id": goal_code.id,
        "category_id": goal_category.id,
        "observation_type_id": goal_code.observation_type_id.id,
        "state_id": state.id,
        "period_start": day(index),
        "target_min": goal_code.target_fix_min or goal_code.target_ratio_min,
        "target_max": goal_code.target_fix_max or goal_code.target_ratio_max,
    }
    if goal_code.target_code_ids:
        vals.update(
            target_code_operator=goal_code.target_code_operator,
            target_code_ids=[(6, 0, goal_code.target_code_ids.ids)],
        )
    if code == "completed":
        vals.update(achievement_id=achievements[:1].id, period_end=day(index + 10))
    env["ni.goal"].create(vals)

# ------------------------------------------------------------------ devices (P3-3)

manufacturer = env["res.partner"].create(
    {"name": "Sample Device Maker", "is_company": True}
)
device_types = env["ni.device.type"].create(
    [{"name": "Sample Monitor"}, {"name": "Sample Mobility Aid"}]
)
dispose_type = env["ni.device.dispose.type"].create({"name": "Sample Worn Out"})
definition_bp, definition_chair = env["ni.device.definition"].create(
    [
        {
            "name": "Sample BP Monitor",
            "manufacturer_id": manufacturer.id,
            "model_number": "SMP-BP-1",
            "price": 2500,
            "type_ids": [(6, 0, device_types[:1].ids)],
            "observation_type_ids": [(6, 0, bp_type.ids)],
        },
        {
            "name": "Sample Wheelchair",
            "manufacturer_id": manufacturer.id,
            "model_number": "SMP-WC-1",
            "price": 8000,
            "type_ids": [(6, 0, device_types[1:].ids)],
        },
    ]
)
devices = env["ni.device"].create(
    [
        {
            "name": f"Sample Device {index:02d}",
            "definition_id": (definition_bp if index <= 3 else definition_chair).id,
            "serial_number": f"SAMPLE-SN-{index:04d}",
            "received_date": date(2024, index, 1),
            "manufacture_date": date(2023, index, 1),
        }
        for index in range(1, 8)
    ]
)
holder_partner = patients[5].partner_id
Request = env["ni.device.request"]


def device_request(device, request_type, **vals):
    request = Request.create(
        dict({"device_id": device.id, "request_type": request_type}, **vals)
    )
    request.action_submit()
    return request


def approve(request, action="approve"):
    request.with_context(approval_action=action).action_confirm_approval()


def hold(device, employee, partner=False):
    approve(
        device_request(
            device,
            "request_hold",
            new_holder_employee_id=employee.id,
            new_holder_partner_id=partner and partner.id,
            holder_employee_id=employee.id,
            holder_partner_id=partner and partner.id,
            request_reason="<p>Sample borrow</p>",
        )
    )


def current(device, request_type, **vals):
    return device_request(
        device,
        request_type,
        holder_employee_id=device.holder_employee_id.id,
        holder_partner_id=device.holder_partner_id.id,
        **vals,
    )


# 1: held by an employee with a user
hold(devices[0], holder_with_user)
# 2: held by the D11 employee (home address only) for a patient partner
hold(devices[1], holder_home_only, holder_partner)
# 3: borrowed, then returned
hold(devices[2], staff[1])
approve(current(devices[2], "request_return"))
# 4: borrowed, then transferred
hold(devices[3], staff[1])
approve(
    current(
        devices[3],
        "request_transfer",
        new_holder_type="employee",
        new_holder_employee_id=holder_home_only.id,
    )
)
# 5: borrowed, then disposed
hold(devices[4], holder_with_user)
approve(current(devices[4], "request_dispose", dispose_type_id=dispose_type.id))
# 6: a rejected borrow, a pending one and a completed repair
approve(
    device_request(
        devices[5],
        "request_hold",
        new_holder_employee_id=staff[1].id,
        holder_employee_id=staff[1].id,
    ),
    action="reject",
)
Repair = env["ni.device.repair"]
repair = Repair.create(
    {
        "device_id": devices[5].id,
        "damage_date": day(4, 11),
        "note": "<p>Sample broken wheel</p>",
        "estimated_cost": 500,
        "technician_id": manufacturer.id,
    }
)
repair.action_submit()
repair.with_context(state_action="repairing").action_confirm()
repair.write({"repair_result": "repaired", "repair_cost": 450, "repair_duration": 2})
repair.with_context(state_action="repair_result").action_confirm()
device_request(
    devices[5],
    "request_hold",
    new_holder_employee_id=staff[1].id,
    holder_employee_id=staff[1].id,
)
# 7: lost, with a repair that could not be done before
repair = Repair.create({"device_id": devices[6].id, "damage_date": day(5, 9)})
repair.action_submit()
repair.with_context(state_action="repairing").action_confirm()
repair.write({"repair_result": "not_repairable"})
repair.with_context(state_action="repair_result").action_confirm()
env["ni.device.report.lost.wizard"].create(
    {"device_id": devices[6].id, "action_type": "lost", "note": "Sample lost"}
).action_confirm()

for index, enc in enumerate(open_encounters[:3]):
    env["ni.device.usage"].create(
        {
            "device_id": devices[0].id,
            "patient_id": enc.patient_id.id,
            "occurrence": day(6, 9 + index),
            "state": "completed" if index else "in-progress",
            "user_id": holder_with_user.user_id.id,
            "latitude": 13.7563 + index / 100,
            "longitude": 100.5018 + index / 100,
        }
    )

# -------------------------------------------------------------- medication (P3-4)

uom_unit_categ = ref("uom.product_uom_categ_unit")
user_unit = env["uom.uom"].create(
    {
        "name": "Sample Strip of 10",
        "category_id": uom_unit_categ.id,
        "uom_type": "bigger",
        "factor_inv": 10,
        "alias": "strip",
    }
)
units = {
    name: ref(f"ni_medication.uom_{name}")
    for name in (
        "mg",
        "ml",
        "mcg",
        "sq_cm",
        "tablets",
        "tablet",
        "capsule",
        "bottle",
        "patch",
    )
}
form = env["ni.medication.form"].search([], limit=1, order="id")
medications = env["ni.medication"].create(
    [
        {
            "name": "Sample Paracetamol 500 mg",
            "form_id": form.id,
            "amount_numerator": 500,
            "amount_numerator_unit": units["mg"].id,
            "amount_denominator": 1,
            "amount_denominator_unit": units["tablets"].id,
            "dose_unit_id": units["tablet"].id,
            "condition_code_ids": [(6, 0, condition_codes[:1].ids)],
        },
        {
            "name": "Sample Syrup 120 mg/5 mL",
            "amount_numerator": 120,
            "amount_numerator_unit": units["mg"].id,
            "amount_denominator": 5,
            "amount_denominator_unit": units["ml"].id,
            "dose_unit_id": units["ml"].id,
        },
        {
            "name": "Sample Inhaler 100 mcg",
            "amount_numerator": 100,
            "amount_numerator_unit": units["mcg"].id,
            "amount_denominator": 1,
            "amount_denominator_unit": ref("ni_medication.uom_actuation").id,
            "dose_unit_id": ref("ni_medication.uom_actuation").id,
        },
        {
            "name": "Sample Patch 10 cm2",
            "amount_numerator": 10,
            "amount_numerator_unit": units["sq_cm"].id,
            "amount_denominator": 1,
            "amount_denominator_unit": units["patch"].id,
            "dose_unit_id": units["patch"].id,
        },
        {
            "name": "Sample Vitamin strip",
            "amount_numerator": 1,
            "amount_numerator_unit": units["capsule"].id,
            "amount_denominator": 1,
            "amount_denominator_unit": user_unit.id,
            "dose_unit_id": units["capsule"].id,
        },
    ]
)
env["ni.medication.ingredient"].create(
    {
        "medication_id": medications[1].id,
        "name": "Sample active ingredient",
        "is_active": True,
        "strength_numerator": 24,
        "strength_numerator_unit": units["mg"].id,
        "strength_denominator": 1,
        "strength_denominator_unit": units["ml"].id,
    }
)
admin_location = env["ni.medication.admin.location"].search([], limit=1, order="id")
route = env["ni.medication.dosage.route"].search([], limit=1, order="id")
method = env["ni.medication.dosage.method"].search([], limit=1, order="id")
meal_period = env["ni.medication.dosage.period_meal"].search([], limit=1, order="id")
Med = env["ni.medication.request"]
med_requests = Med
for index, enc in enumerate(open_encounters[:4] | finished[:2]):
    medication = medications[index % len(medications)]
    vals = {
        "name": medication.name,
        "medication_id": medication.id,
        "patient_id": enc.patient_id.id,
        "encounter_id": enc.id,
        "category_id": admin_location.id,
        "quantity": 10 + index,
        "dose": 1 + index % 2,
        "dose_unit_id": medication.dose_unit_id.id,
        "route_id": route.id,
        "method_id": method.id,
    }
    if index % 2:
        vals.update(
            timing_type="meal",
            meal_timing="PC",
            meal_period_ids=[(6, 0, meal_period.ids)],
        )
    else:
        vals.update(
            timing_type="custom",
            timing_frequency=2,
            timing_period=1,
            timing_tod=[(0, 0, {"start_time": 8.0, "end_time": 9.0})],
        )
    med_requests |= Med.create(vals)
for request in med_requests[:4]:
    action = request.action_dispense()
    Dispense = env["ni.medication.dispense"]
    ctx = {
        k[8:]: v
        for k, v in action["context"].items()
        if k.startswith("default_") and k[8:] in Dispense._fields
    }
    ctx.update(state="completed", occurrence=day(7, 10), quantity=request.quantity)
    # keep the schedule copy action_dispense() gives: the dispense has its own
    dispense = Dispense.create(ctx)
    if request.timing_tod:
        assert (
            dispense.timing_id and dispense.timing_id != request.timing_id
        ), "dispense shares or lacks the prescription schedule"
        assert dispense.timing_frequency == request.timing_frequency, (
            dispense.timing_frequency,
            request.timing_frequency,
        )
        assert dispense.timing_tod.mapped("start_time") == request.timing_tod.mapped(
            "start_time"
        ), "dispense lost the times of day"
        assert not dispense.timing_tod & request.timing_tod, "times of day shared"
Statement = env["ni.medication.statement"]
for index, patient in enumerate(patients[:4]):
    medication = medications[index]
    Statement.create(
        {
            "name": medication.name,
            "medication_id": medication.id,
            "patient_id": patient.id,
            "state": ("in-progress", "completed", "suspended", "abort")[index],
            "occurrence": day(-60 + index),
            "dose": 1,
            "dose_unit_id": medication.dose_unit_id.id,
            "condition_ids": [(6, 0, patient.condition_problem_ids[:1].ids)],
        }
    )
suggest = env["ni.medication.suggest"].create({"name": "Sample Fever Set"})
env["ni.medication.suggest.line"].create(
    {
        "suggest_id": suggest.id,
        "medication_id": medications[0].id,
        "quantity": 10,
        "dose": 1,
        "dose_unit_id": medications[0].dose_unit_id.id,
    }
)

# ------------------------------------------------------------- appointments (P3-5)

company.partner_id.write({"partner_latitude": 13.7563, "partner_longitude": 100.5018})
for index, patient in enumerate(patients[:4]):
    patient.partner_id.write(
        {
            "partner_latitude": 13.70 + index / 50,
            "partner_longitude": 100.50 + index / 50,
        }
    )
appointment_types = env["ni.appointment.type"].search([], order="id")
instruction = env["ni.appointment.instruction"].create(
    {"name": "Sample fasting 8 hours"}
)
cancel_reason = env["ni.appointment.cancel.reason"].search([], limit=1, order="id")
Appointment = env["ni.appointment"]


def appointment(patient, start, **vals):
    values = {
        "name": "Sample follow-up",
        "patient_id": patient.id,
        "performer_id": holder_with_user.id,
        "type_id": appointment_types[0].id,
        "start": start,
        "stop": start + timedelta(minutes=30),
        "partner_ids": [(6, 0, [])],
        "instruction_ids": [(6, 0, instruction.ids)],
    }
    values.update(vals)
    return Appointment.create(values)


appointment(patients[0], day(14, 9))  # draft
active = appointment(patients[1], day(15, 10), type_id=appointment_types[-1].id)
active.action_active()
cancelled = appointment(patients[2], day(16, 13))
cancelled.action_active()
env["ni.appointment.cancel.wizard"].create(
    {
        "appointment_id": cancelled.id,
        "cancel_reason_id": cancel_reason.id,
        "cancel_note": "Sample cancelled",
    }
).action_cancel()
revoked = appointment(patients[3], day(17, 8, 30))
revoked.action_active()
revoked.action_revoked()
followup_encounter = finished[0]
followup = appointment(
    followup_encounter.patient_id,
    day(21, 9),
    encounter_id=followup_encounter.id,
    reason_condition_ids=[
        (6, 0, followup_encounter.patient_id.condition_problem_ids[:1].ids)
    ],
)
followup.action_active()
# An all-day appointment.
allday = appointment(patients[4], day(22, 0), allday=True, stop=day(22, 0))
allday.action_active()

# ---------------------------------------------- reception, bulk and rating (P3-6)

titles = env["res.partner.title"].search([], limit=2, order="id")
allergy_code = env["ni.allergy.code"].search([], limit=1, order="id")
Reception = env["ni.reception"]
receptions = Reception.create(
    [
        {
            "name": "Sample Reception Patient 1",
            "title": titles[:1].id,
            "class_id": enc_class.id,
            "gender": "female",
            "birthdate": date(1948, 3, 4),
            "identification_id": "8000000000011",
            "mobile": "0800000011",
            "phone": "020000011",
            "chief_complaint": "Sample fever",
            "body_weight": 55,
            "body_height": 155,
            "bp_s": 130,
            "bp_d": 85,
            "allergy_code_ids": [(6, 0, allergy_code.ids)],
            "condition_problem_ids": [(6, 0, condition_codes[:1].ids)],
            "period_start": day(30, 8),
            "performer_id": holder_with_user.id,
        },
        {
            "name": "Sample Reception Patient 2",
            "title": titles[1:2].id or titles[:1].id,
            "class_id": enc_class.id,
            "gender": "male",
            "birthdate": date(1955, 11, 12),
            "mobile": "0800000012",
            "encounter_identifier_type": "manual",
            "encounter_identifier": "SAMPLE-AN-0001",
            "period_start": day(30, 9),
        },
        {
            "name": "Sample Reception Draft",
            "class_id": enc_class.id,
            "gender": "female",
            "mobile": "0800000013",
            "period_start": day(30, 10),
        },
    ]
)
for reception in receptions[:2]:
    reception.action_submit()

bulk_patients = patients[5:8]
env["ni.encounter.bulk"].create(
    {
        "class_id": enc_class.id,
        "calendar_id": company.resource_calendar_id.id,
        "period_start": day(31, 8),
        "patient_ids": [(6, 0, bulk_patients.ids)],
        "state": "confirm",
    }
).action_create()

rated = finished[:3]
for index, enc in enumerate(rated[:2]):
    enc.rating_apply(
        5 - index * 2, token=enc._rating_get_access_token(), feedback="Sample"
    )
# Only the token: the /rate/<token> link was sent but not answered yet.
rated[2:3]._rating_get_access_token()

# ----------------------------------------------------------------- care plans (P3-7)

careplan_category = env["ni.careplan.category"].create(
    {
        "name": "Sample Chronic Care",
        "goal_category_id": goal_category.id,
        "observation_code_ids": [(6, 0, bp_type.ids)],
    }
)
service = env["ni.service"].search([], limit=1, order="id")
template = env["ni.careplan.template"].create(
    {
        "name": "Sample Care Plan Template",
        "category_id": careplan_category.id,
        "condition_code_ids": [(6, 0, condition_codes[:1].ids)],
        "goal_code_ids": [(6, 0, goal_fix.ids)],
        "observation_type_ids": [(6, 0, bp_type.ids)],
        "service_request_ids": [
            (
                0,
                0,
                {
                    "name": "Sample home visit",
                    "service_ids": [(6, 0, service.ids)],
                },
            )
        ],
        "medication_request_ids": [
            (
                0,
                0,
                {
                    "name": medications[0].name,
                    "medication_id": medications[0].id,
                    "quantity": 30,
                    "dose": 1,
                    "dose_unit_id": medications[0].dose_unit_id.id,
                    "timing_frequency": 2,
                    "timing_period": 1,
                    "timing_tod": [(0, 0, {"start_time": 8.0, "end_time": 9.0})],
                },
            )
        ],
    }
)
condition_code = condition_codes[:1]
careplans = env["ni.careplan"]
for index, patient in enumerate(patients[:4]):
    condition = env["ni.condition"].search(
        [("patient_id", "=", patient.id), ("code_id", "=", condition_code.id)], limit=1
    ) or env["ni.condition"].create(
        {
            "patient_id": patient.id,
            "name": condition_code.name,
            "code_id": condition_code.id,
            "clinical_state": "active",
        }
    )
    wizard = env["ni.careplan.wizard"].create(
        {
            "patient_id": patient.id,
            "condition_ids": [(6, 0, condition.ids)],
            "template_id": template.id,
            "category_id": careplan_category.id,
            "period_start": day(40 + index),
        }
    )
    wizard.action_next_step1_to_2()
    wizard.action_next_step2_to_3()
    wizard.action_next_step3_to_4()
    wizard.action_next_step4_to_5()
    action = wizard.action_save_draft() if index == 0 else wizard.action_confirm()
    careplans |= env["ni.careplan"].browse(action["res_id"])
careplans[2].write(
    {
        "achievement_id": achievements[:1].id,
        "achievement_reason": "<p>Sample goal reached</p>",
    }
)
careplans[2].action_complete()
careplans[3].action_revoked()

# --------------------------------------------------------------- groups (P3-4/6)

sample_users = env["res.users"].search(
    [("login", "like", "sample.p2staff")], order="id"
)
ref("ni_reception.group_user").users = [(4, u.id) for u in sample_users[:2]]
ref("ni_reception.group_manager").users = [(4, sample_users[2].id)]
ref("ni_medication.group_requester").users = [(4, sample_users[3].id)]
ref("ni_medication.group_dispenser").users = [(4, sample_users[4].id)]
ref("ni_medication.group_manager").users = [(4, sample_users[5].id)]

params.set_param(MARKER, "1")
env.cr.commit()


def count(model):
    return env[model].with_context(active_test=False).search_count([])


print(
    "OK: P3 sample data loaded: "
    + ", ".join(
        f"{count(m)} {m}"
        for m in (
            "ni.flag",
            "ni.flag.recommendation",
            "ni.goal",
            "ni.device",
            "ni.device.request",
            "ni.device.holder",
            "ni.device.repair",
            "ni.device.usage",
            "ni.medication",
            "ni.medication.request",
            "ni.medication.dispense",
            "ni.medication.statement",
            "ni.appointment",
            "ni.reception",
            "rating.rating",
            "ni.careplan",
            "survey.user_input",
        )
    ),
    file=sys.stderr,
)
