#  Copyright (c) 2026 NSTDA
# pylint: disable=print-used
"""gen_city_csv.py <dataset dir> <odoo base res.country.state.csv> <out res.city.csv>

One res.city per (sub-district code, postcode) of thailand-geography-json, named like
the 16.0 OCA data: "แขวงX, เขตY" in Bangkok, "ต.X, อ.Y" elsewhere."""

import csv
import json
import sys

src, states_csv, out = sys.argv[1:]
subs = json.load(open(f"{src}/subdistricts.json", encoding="utf-8"))
dists = {
    d["districtCode"]: d
    for d in json.load(open(f"{src}/districts.json", encoding="utf-8"))
}
state_xmlid = {}
for row in csv.DictReader(open(states_csv, encoding="utf-8")):
    if row["country_id:id"] == "base.th":
        state_xmlid[row["code"]] = "base." + row["id"]
rows = []
for s in sorted(subs, key=lambda s: s["subdistrictCode"]):
    d = dists[s["districtCode"]]
    bkk = s["provinceCode"] == 10
    sub_name = s["subdistrictNameTh"].strip()
    dist_name = d["districtNameTh"].strip()
    name = f"แขวง{sub_name}, เขต{dist_name}" if bkk else f"ต.{sub_name}, อ.{dist_name}"
    state = state_xmlid[f"TH-{s['provinceCode']}"]
    multi = len(s["postalCodes"]) > 1
    for p in s["postalCodes"]:
        rows.append(
            {
                "id": f"city_th_{s['subdistrictCode']}_{p['postalCode']}",
                "name": name,
                "zipcode": str(p["postalCode"]),
                "state_id:id": state,
                "country_id:id": "base.th",
                "district_code": str(s["districtCode"]),
                "sub_district_code": str(s["subdistrictCode"]),
                "zip_area": p["detailTh"] if multi else "",
            }
        )
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(
    len(rows),
    "rows",
    len({r["sub_district_code"] for r in rows}),
    "sub-districts",
    sum(1 for r in rows if r["zip_area"]),
    "multi-zip rows",
)
