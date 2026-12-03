#  Copyright (c) 2026 NSTDA

{
    "name": "Thai Address Base",
    "summary": "Thai sub-districts and postcodes as cities, with the address split",
    "version": "18.0.1.0.0",
    "development_status": "Alpha",
    "category": "Localization",
    "author": "NSTDA, Piruin P.",
    "website": "https://nirun.life/",
    "license": "LGPL-3",
    "maintainers": ["piruin"],
    "depends": ["base_address_extended"],
    "data": [
        "data/res_country_data.xml",
        "data/res.city.csv",
        "views/res_city_views.xml",
    ],
    "pre_init_hook": "pre_init_hook",
    "post_init_hook": "post_init_hook",
    "application": False,
    "auto_install": False,
    "installable": True,
}
