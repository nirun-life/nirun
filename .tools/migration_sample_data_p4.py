#  Copyright (c) 2026 NSTDA
"""Sample data for the Phase 4 data migration check (nirun-life/nirun#205).

Adds, on top of ``migration_sample_data_p1.py`` … ``migration_sample_data_p3.py``,
records that cover the known data risks of the Thai localization modules on the
16.0 -> 19.0 upgrade:

- the Thai sub-districts (``res.city`` and ``res.city.zip`` from the
  ``l10n_th_base_location`` file, as production has them) and Thai titles;
- patients created from smart card reads (generated test citizen IDs, card
  strings built from made-up data): title, names, Thai address on ``zip_id``,
  card dates including an unknown day and a lifelong card; a second read of the
  same card; existing patients with a Thai nationality and a test citizen ID
  (stored ``display_identification_id``) and a Thai address on the partner;
- disability status and type observations (disabled, not disabled, an older
  status that a newer one replaces);
- patient coverages and the coverage chosen on encounters; receptions with a
  Thai address, a coverage and an NHSO claim code (stored, no API call);
- TMT (GPU) medications, one of them with a unit that ``_search_unit`` creates;
- the full ICD-9-CM and ICD-10-TM code lists (16,861 + 41,371 codes, from the
  modules' 16.0 data files, with their xmlids), conditions and procedures that
  use them. With ``ICD_XMLIDS=drop`` in the environment the code xmlids are
  removed afterwards, for codes imported another way (D14 on #204).

Run once, through the Odoo shell, on the Phase 3 sample database with the
Phase 4 modules installed (OCA ``l10n-thailand`` and ``partner-contact`` 16.0 in
the addons path for ``l10n_th_base_location``):

    odoo-bin -c odoo16.conf -d nirun_p4 --without-demo=all --stop-after-init \
        -i l10n_th_ni_patient,l10n_th_ni_patient_disability,\
l10n_th_ni_patient_address,l10n_th_ni_coverage,l10n_th_ni_reception,\
l10n_th_nhso_authen,l10n_th_ni_medication_tmt,l10n_th_icd9cm,l10n_th_icd10tm
    odoo-bin shell -c odoo16.conf -d nirun_p4 --no-http \
        < .tools/migration_sample_data_p4.py

The ICD lists take a few minutes. All names, numbers, citizen IDs and dates are
made up; the script holds no personal data.
"""

# pylint: disable=print-used
import os
import sys
from datetime import date, datetime, timedelta

from stdnum.th import pin

from odoo.tools import convert_file

# 'env' is injected by the Odoo shell via exec() — pull it from globals so
# static analysis tools see it as a defined name.
env = globals().get("env")
if env is None:
    print(
        "ERROR: run via  python odoo-bin shell -c odoo.conf -d <db> --no-http"
        " < .tools/migration_sample_data_p4.py",
        file=sys.stderr,
    )
    sys.exit(1)

MARKER = "nirun.migration_sample_data_p4"
params = env["ir.config_parameter"].sudo()
if params.get_param(MARKER):
    print("ERROR: sample data already loaded in this database", file=sys.stderr)
    sys.exit(1)
if not params.get_param("nirun.migration_sample_data_p3"):
    print("ERROR: run migration_sample_data_p3.py first", file=sys.stderr)
    sys.exit(1)
ICD_XMLIDS = os.environ.get("ICD_XMLIDS", "keep")
if ICD_XMLIDS not in ("keep", "drop"):
    print("ERROR: ICD_XMLIDS must be keep or drop", file=sys.stderr)
    sys.exit(1)

env = env(context=dict(env.context, tracking_disable=True, lang="en_US"), su=True)
ref = env.ref

# Same fixed dates as the Phase 1 to 3 scripts.
BASE = datetime(2025, 6, 2, 9, 0)


def day(n, hour=9, minute=0):
    return BASE.replace(hour=hour, minute=minute) + timedelta(days=n)


def test_pin(number):
    """A valid Thai citizen ID built from a test prefix (check digit included)."""
    base = f"19999{number:07d}"
    return base + pin.calc_check_digit(base)


company = env.company
thailand = ref("base.th")
patients = env["ni.patient"].search([("identifier", "like", "SAMPLE-")], order="id")
encounters = (
    env["ni.encounter"]
    .with_context(active_test=False)
    .search([("patient_id", "in", patients.ids)], order="id")
)
open_encounters = encounters.filtered(lambda e: e.state == "in-progress")
staff = env["hr.employee"].search([("name", "like", "Sample Staff")], order="id")
enc_class = ref("ni_patient.class_AMB")
assert len(patients) == 8 and open_encounters and staff, "Phase 1 data not found"

# ------------------------------------------------------ Thai locations (P4-1, D13)

City = env["res.city"]
Zip = env["res.city.zip"]
if not Zip.search_count([("city_id.country_id", "=", thailand.id)]):
    env["city.zip.geonames.import"].create(
        {"country_ids": [(6, 0, thailand.ids)], "location_thailand_language": "th"}
    ).run_import()


def sub_district(name):
    city = City.search([("name", "=", name), ("country_id", "=", thailand.id)])
    assert len(city) == 1, f"sub-district {name} not found"
    return city.zip_ids[:1]


# The card writes "ตำบล"/"อำเภอ" in full; the location file uses "ต."/"อ.".
ZIP_PAKNAM = sub_district("ต.ปากน้ำ, อ.เมืองสมุทรปราการ")
ZIP_SANO = sub_district("ต.โสน, อ.ขุขันธ์")
ZIP_BANBUENG = sub_district("ต.บ้านบึง, อ.บ้านไร่")
ZIP_BANGKOK = sub_district("แขวงพระบรมมหาราชวัง, เขตพระนคร")

Title = env["res.partner.title"]
thai_titles = {}
for name, shortcut in (("นาย", "นาย"), ("นาง", "นาง"), ("นางสาว", "น.ส.")):
    thai_titles[name] = Title.search([("name", "=", name)], limit=1) or Title.create(
        {"name": name, "shortcut": shortcut}
    )

# ------------------------------------------------------ smart cards (P4-1)


def card_data(
    citizen_id,
    title,
    first,
    last,
    first_en,
    last_en,
    house,
    sub,
    district,
    province,
    birth,
    issued,
    expires,
    card_ref,
):
    """A card string in the reader's layout (fields split by '#')."""
    fields = [
        citizen_id,  # 0
        title,  # 1
        first,  # 2
        "",  # 3 middle name
        last,  # 4
        "Mr." if title == "นาย" else "Mrs.",  # 5 English title
        first_en,  # 6
        "",  # 7
        last_en,  # 8
        house,  # 9 house number
        "หมู่ที่ 1",  # 10
        "",  # 11 lane
        "",  # 12 road
        "",  # 13
        sub,  # 14 sub-district
        district,  # 15 district
        province,  # 16 province
        "",  # 17
        birth,  # 18 Buddhist-era YYYYMMDD
        "อำเภอตัวอย่าง",  # 19 issuer
        issued,  # 20
        expires,  # 21
        card_ref,  # 22
    ]
    return "#".join(fields)


Smartcard = env["ni.patient.smartcard"]
CARDS = [
    (
        test_pin(1),
        "นาย",
        "สมมติ",
        "ทดสอบหนึ่ง",
        "Sommut",
        "Thodsobnueng",
        "1/1",
        "ตำบลปากน้ำ",
        "อำเภอเมืองสมุทรปราการ",
        "จังหวัดสมุทรปราการ",
        "25000315",
        "25650101",
        "25740314",
        "SAMPLE-CARD-1",
    ),
    (
        test_pin(2),
        "นาง",
        "ตัวอย่าง",
        "ทดสอบสอง",
        "Tuayang",
        "Thodsobsong",
        "22",
        "ตำบลโสน",
        "อำเภอขุขันธ์",
        "จังหวัดศรีสะเกษ",
        "24900000",  # unknown month and day: read as 1 January
        "25660601",
        "99999999",  # lifelong card: no expiry date
        "SAMPLE-CARD-2",
    ),
    (
        test_pin(3),
        "นางสาว",
        "จำลอง",
        "ทดสอบสาม",
        "Jamlong",
        "Thodsobsam",
        "333",
        "ตำบลบ้านบึง",
        "อำเภอบ้านไร่",
        "จังหวัดอุทัยธานี",
        "25300700",  # unknown day: read as the 1st
        "25670201",
        "25760131",
        "SAMPLE-CARD-3",
    ),
]
card_patients = env["ni.patient"]
for index, values in enumerate(CARDS):
    card = Smartcard.create(
        {
            "card_data": card_data(*values),
            "reader": "Sample Reader",
            "device": "Sample Device",
            "device_serial_number": f"SAMPLE-SN-{index + 1}",
            "latitude": 13.6,
            "longitude": 100.6,
        }
    )
    # A new patient from the card, as the reception desk does it
    patient = env["ni.patient"].create(
        {
            "name": f"{values[2]} {values[3]}",
            "identifier": f"SAMPLE-P4-{index + 1}",
            "identification_id": values[0],
            "nationality_id": thailand.id,
        }
    )
    card.update_to(patient)
    patient.smartcard_id = card
    patient.partner_id.title = card.title_id
    card_patients |= patient
# A second read of the first card, a year later
second = Smartcard.create({"card_data": card_data(*CARDS[0])})
second.write({"patient_id": card_patients[0].id})
card_patients[0].smartcard_id = second

# Existing patients become Thai citizens with a Thai address on the partner
for index, patient in enumerate(patients[:4]):
    patient.write(
        {"nationality_id": thailand.id, "identification_id": test_pin(10 + index)}
    )
for patient, zip_location in zip(patients[:3], (ZIP_PAKNAM, ZIP_SANO, ZIP_BANGKOK)):
    patient.partner_id.write(
        {"zip_id": zip_location.id, "street": "99 หมู่ที่ 9", "street2": False}
    )

# ------------------------------------------------------ disability (P4-1)

status_type = ref("l10n_th_ni_patient_disability.type_disability_status")
type_type = ref("l10n_th_ni_patient_disability.type_disability_type_th")
disabled = ref("l10n_th_ni_patient_disability.disabled")
not_disabled = ref("l10n_th_ni_patient_disability.not_disabled")
Observation = env["ni.observation"]
Observation.create(
    [
        {
            "patient_id": card_patients[0].id,
            "type_id": status_type.id,
            "occurrence": day(40),
            "value_code_id": disabled.id,
        },
        {
            "patient_id": card_patients[0].id,
            "type_id": type_type.id,
            "occurrence": day(40),
            "value_code_ids": [
                (
                    6,
                    0,
                    [
                        ref("l10n_th_ni_patient_disability.th_dis_mobility").id,
                        ref("l10n_th_ni_patient_disability.th_dis_vision").id,
                    ],
                )
            ],
        },
        # An older "disabled" status, replaced by a newer "not disabled"
        {
            "patient_id": card_patients[1].id,
            "type_id": status_type.id,
            "occurrence": day(10),
            "value_code_id": disabled.id,
        },
        {
            "patient_id": card_patients[1].id,
            "type_id": status_type.id,
            "occurrence": day(41),
            "value_code_id": not_disabled.id,
        },
        {
            "patient_id": patients[2].id,
            "type_id": status_type.id,
            "occurrence": day(42),
            "value_code_id": disabled.id,
        },
        {
            "patient_id": patients[2].id,
            "type_id": type_type.id,
            "occurrence": day(42),
            "value_code_ids": [
                (6, 0, ref("l10n_th_ni_patient_disability.th_dis_intellectual").ids)
            ],
        },
    ]
)

# ------------------------------------------------------ coverage (P4-2)

ucs = ref("l10n_th_ni_coverage.cov_UCS")
sss = ref("l10n_th_ni_coverage.cov_SSS")
ofc = ref("l10n_th_ni_coverage.cov_OFC")
for patient, types in zip(patients[:3] | card_patients[:1], (ucs, ucs | sss, ofc, ucs)):
    patient.coverage_type_ids = [(4, t.id) for t in types]
for enc in open_encounters.filtered(lambda e: e.patient_id in patients[:3]):
    enc.coverage_type_id = enc.patient_id.coverage_type_ids[-1:]
card_encounters = env["ni.encounter"].create(
    [
        {
            "patient_id": patient.id,
            "class_id": enc_class.id,
            "period_start": day(43, 8 + index),
        }
        for index, patient in enumerate(card_patients)
    ]
)
card_encounters[0].coverage_type_id = ucs
card_encounters[0].claim_code = "SAMPLE-CLAIM-ENC-1"

# ------------------------------------------------------ receptions (P4-2)


def location_values(zip_location):
    """What the address auto-completion fills in from a sub-district."""
    city = zip_location.city_id
    return {
        "city_id": city.id,
        "zip": zip_location.name,
        "state_id": city.state_id.id,
        "country_id": city.country_id.id,
    }


Reception = env["ni.reception"]
receptions = Reception.create(
    [
        {
            "name": "Sample Thai Reception 1",
            "title": thai_titles["นาง"].id,
            "class_id": enc_class.id,
            "gender": "female",
            "birthdate": date(1960, 2, 2),
            "identification_id": test_pin(20),
            "mobile": "0800000021",
            "street": "21 หมู่ที่ 2",
            "zip_id": ZIP_BANBUENG.id,
            **location_values(ZIP_BANBUENG),
            "coverage_type_ids": [(6, 0, ucs.ids)],
            "coverage_type_id": ucs.id,
            "claim_code": "SAMPLE-CLAIM-1",
            "period_start": day(44, 8),
            "performer_id": staff[0].id,
        },
        {
            "name": "Sample Thai Reception 2",
            "title": thai_titles["นาย"].id,
            "class_id": enc_class.id,
            "gender": "male",
            "birthdate": date(1945, 9, 9),
            "identification_id": test_pin(21),
            "street": "22 ถนนตัวอย่าง",
            "zip_id": ZIP_BANGKOK.id,
            **location_values(ZIP_BANGKOK),
            "coverage_type_ids": [(6, 0, (ofc | ucs).ids)],
            "coverage_type_id": ofc.id,
            "period_start": day(44, 9),
            "performer_id": staff[0].id,
        },
    ]
)
receptions[0].action_submit()

# ------------------------------------------------------ TMT medications (P4-2)

gpu = ref("l10n_th_ni_medication_tmt.system_tmt_gpu")
tmt = env["ni.medication"].create(
    [
        {"name": "SAMPLE PARACETAMOL oral tablet, 500 mg (GPU)", "system_id": gpu.id},
        {
            "name": "SAMPLE ORAL SALTS powder for oral solution, 1 ซอง (GPU)",
            "system_id": gpu.id,
        },
        {"name": "SAMPLE TMT medicine (TPU)", "code": "SAMPLE-TPU-1"},
    ]
)
units_before = env["uom.uom"].search_count([])
tmt._process_name()
created_units = env["uom.uom"].search_count([]) - units_before
assert created_units >= 1, "no unit created by _search_unit"

# ------------------------------------------------------ ICD code lists (P4-3)


def load(module, files):
    for path in files:
        convert_file(env.cr, module, path, {}, "init", noupdate=True)


load("l10n_th_icd9cm", ["data/ni_procedure_code_data.xml"])
load(
    "l10n_th_icd10tm",
    [f"demo/ni_condition_code_data_{n}.xml" for n in range(1, 5)],
)
if ICD_XMLIDS == "drop":
    env.cr.execute(
        "DELETE FROM ir_model_data WHERE model IN ('ni.condition.code',"
        " 'ni.procedure.code') AND module IN ('l10n_th_icd10tm', 'l10n_th_icd9cm')"
    )

icd10 = ref("l10n_th_icd10tm.system_icd_10_tm")
icd9 = ref("l10n_th_icd9cm.system_icd_9_cm")
Code10 = env["ni.condition.code"]
Code9 = env["ni.procedure.code"]
condition_codes = Code10.search(
    [("system_id", "=", icd10.id), ("code", "in", ("I10", "E11.9", "J18.9"))],
    order="code",
)
procedure_codes = Code9.search([("system_id", "=", icd9.id)], limit=2, order="code")
assert len(condition_codes) == 3 and len(procedure_codes) == 2, "ICD codes not loaded"
for index, (enc, code) in enumerate(zip(card_encounters, condition_codes)):
    env["ni.condition"].create(
        {
            "patient_id": enc.patient_id.id,
            "encounter_id": enc.id,
            "code_id": code.id,
            "name": code.name,
            "clinical_state": "active",
            "is_diagnosis": True,
            "period_start": day(43, 10 + index),
        }
    )
for index, enc in enumerate(card_encounters[:2]):
    env["ni.procedure"].create(
        {
            "patient_id": enc.patient_id.id,
            "encounter_id": enc.id,
            "code_id": procedure_codes[index].id,
            "performer_id": staff[index % len(staff)].id,
            "period_start": day(43, 11 + index),
            "period_end": day(43, 12 + index),
            "state": "completed",
        }
    )

params.set_param(MARKER, ICD_XMLIDS)
env.cr.commit()


def count(model, domain=None):
    return env[model].with_context(active_test=False).search_count(domain or [])


print(
    "OK: P4 sample data loaded (ICD xmlids: "
    + ICD_XMLIDS
    + "): "
    + ", ".join(
        f"{count(m, d)} {label}"
        for label, m, d in (
            (
                "Thai sub-districts",
                "res.city.zip",
                [("city_id.country_id", "=", thailand.id)],
            ),
            ("smart cards", "ni.patient.smartcard", None),
            ("Thai citizens", "ni.patient", [("nationality_id", "=", thailand.id)]),
            ("partners on a sub-district", "res.partner", [("zip_id", "!=", False)]),
            ("disabled patients", "ni.patient", [("has_disability", "=", True)]),
            (
                "encounters with a coverage",
                "ni.encounter",
                [("coverage_type_id", "!=", False)],
            ),
            ("receptions on a sub-district", "ni.reception", [("zip_id", "!=", False)]),
            ("GPU medications", "ni.medication", [("system_id", "=", gpu.id)]),
            ("ICD-9-CM codes", "ni.procedure.code", [("system_id", "=", icd9.id)]),
            ("ICD-10-TM codes", "ni.condition.code", [("system_id", "=", icd10.id)]),
        )
    )
    + f", {created_units} unit(s) created by TMT",
    file=sys.stderr,
)
