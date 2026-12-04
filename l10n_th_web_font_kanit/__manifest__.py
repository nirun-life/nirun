#  Copyright (c) 2023 NSTDA

{
    "name": "Kanit Font",
    "summary": "Kanit Font for Odoo",
    "version": "17.0.1.0.0",
    "development_status": "Alpha",
    "category": "Website",
    "author": "NSTDA, Piruin P.",
    "website": "https://nirun.life/",
    "license": "LGPL-3",
    "maintainers": ["piruin"],
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "l10n_th_web_font_kanit/static/src/scss/fonts.scss",
        ],
        "web.assets_frontend": [
            "l10n_th_web_font_kanit/static/src/scss/fonts.scss",
        ],
    },
    "application": False,
    "auto_install": False,
    "installable": True,
}
