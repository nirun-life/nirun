#  Copyright (c) 2023 NSTDA

{
    "name": "Appointment - Website",
    "summary": "Website portal for patients to book appointments",
    "version": "19.0.1.0.0",
    "development_status": "Alpha",
    "category": "Medical",
    "author": "NSTDA, Piruin P.",
    "website": "https://nirun.life/",
    "license": "LGPL-3",
    "maintainers": ["piruin"],
    "depends": [
        "ni_appointment",
        "website",
        "partner_location",
        "ni_related_person",
        "ni_partner_mobile",
    ],
    "data": [
        "data/website_data.xml",
        "views/ni_appointment_template.xml",
        "views/ni_patient_related_person_views.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "ni_appointment_website/static/src/interactions/appointment_slot_count.esm.js"
        ]
    },
    "application": False,
    "auto_install": False,
    "installable": True,
}
