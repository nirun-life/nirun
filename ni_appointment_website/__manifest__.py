#  Copyright (c) 2023 NSTDA

{
    "name": "Appointment - Website",
    "summary": "Website portal for patients to book appointments",
    "version": "16.0.0.2.0",
    "development_status": "Alpha",
    "category": "Medical",
    "author": "NSTDA, Piruin P.",
    "website": "https://nirun.life/",
    "license": "LGPL-3",
    "maintainers": ["piruin"],
    "depends": ["ni_appointment", "website", "partner_location", "ni_related_person"],
    "data": [
        "data/website_data.xml",
        "views/ni_appointment_template.xml",
        "views/ni_patient_related_person_views.xml",
    ],
    "assets": {
        "web.assets_frontend": ["ni_appointment_website/static/js/appointment.js"]
    },
    "application": False,
    "auto_install": False,
    "installable": True,
}
