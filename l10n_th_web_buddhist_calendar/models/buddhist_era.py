#  Copyright (c) 2026 NSTDA
"""Buddhist Era (B.E.) years for Thai users, on the server side.

The year is converted in the formatted text, after the core formatting ran:
never shift the date itself (``date + relativedelta(years=543)``), because 543
is not a multiple of 4, so 29 Feb of a leap year would become 28 Feb.
"""

import re

BE_OFFSET = 543
BUDDHIST_LANG = "th_TH"

_YEAR = re.compile(r"(?<!\d)\d{4}(?!\d)")


def is_buddhist_lang(lang_code):
    return lang_code == BUDDHIST_LANG


def to_buddhist_years(text):
    """Return ``text`` with every four-digit (C.E.) year moved to B.E."""
    if not isinstance(text, str):
        return text
    return text.__class__(
        _YEAR.sub(lambda match: str(int(match.group()) + BE_OFFSET), text)
    )
