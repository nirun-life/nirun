#  Copyright (c) 2023 NSTDA

{
    "name": "Buddhist Calendar",
    "summary": "Change display years to B.E.",
    "version": "18.0.1.0.0",
    "development_status": "Alpha",
    "category": "Website",
    "author": "NSTDA, Piruin P.",
    "website": "https://nirun.life/",
    "license": "LGPL-3",
    "maintainers": ["piruin"],
    "depends": ["web", "mail"],
    "assets": {
        "web.assets_backend": [
            "l10n_th_web_buddhist_calendar/static/src/**/*.js",
        ],
        "web.assets_unit_tests": [
            "l10n_th_web_buddhist_calendar/static/tests/**/*.test.js",
        ],
    },
    "application": False,
    "auto_install": False,
    "installable": True,
}
