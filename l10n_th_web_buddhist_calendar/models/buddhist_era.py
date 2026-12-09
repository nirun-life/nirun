#  Copyright (c) 2026 NSTDA
"""Buddhist Era (B.E.) years for Thai users, on the server side.

Only the year fields of the babel (LDML) pattern are converted: before babel
formats the value, they are replaced by the B.E. year as literal text, so the
other fields (time zone offset ``Z``, time, day, any number in a literal) are
printed as the core prints them.

The year is written without quotes: digits and Thai letters are not pattern
letters, so babel prints them as they are. A quoted year would join a quoted
literal next to it (``'FY 'yyyy`` → ``'FY ''2568'``) into ``''``, which babel
prints as an apostrophe.

Never shift the date itself (``date + relativedelta(years=543)``): 543 is not
a multiple of 4, so 29 Feb of a leap year would become 28 Feb.

The conversion runs only inside :func:`buddhist_era`, which this module's
overrides open around the core formatting, and only for the Thai locale.
"""

import inspect
import re
from contextlib import contextmanager
from contextvars import ContextVar

import babel
import babel.dates

BE_OFFSET = 543
BUDDHIST_LANG = "th_TH"
NAMED_FORMATS = ("short", "medium", "long", "full")

# Era names of the Thai Buddhist calendar (CLDR th, calendar "buddhist")
ERA_ABBREVIATED = "พ.ศ."
ERA_WIDE = "พุทธศักราช"

# A quoted literal ('...', or '' for a quote), or a run of one pattern letter
_PATTERN_TOKEN = re.compile(r"'[^']*'|([A-Za-z])\1*")

# Week group labels, built by the core as f"W{week} {year:04}" (not by babel)
_WEEK_LABEL = re.compile(r"(W\d+ )(\d+)")

_ACTIVE = ContextVar("l10n_th_web_buddhist_calendar_active", default=False)


def is_buddhist_lang(lang_code):
    return lang_code == BUDDHIST_LANG


@contextmanager
def buddhist_era():
    """Format the years of Thai dates in B.E. within this block."""
    token = _ACTIVE.set(True)
    try:
        yield
    finally:
        _ACTIVE.reset(token)


def _year_text(year, width):
    if width == 2:
        # "yy": the last two digits
        return f"{year % 100:02d}"
    return str(year).zfill(width)


def to_buddhist_pattern(pattern, year, week_year=None):
    """Return the LDML ``pattern`` with its year fields as B.E. text.

    :param str pattern: babel (LDML) pattern, e.g. ``dd/MM/yyyy HH:mm Z``
    :param int year: C.E. calendar year of the value, in its time zone
    :param int week_year: C.E. week-based year (``Y``), if the pattern has one
    """

    def replace(match):
        token = match.group()
        letter = match.group(1)
        if letter in ("y", "u"):
            return _year_text(year + BE_OFFSET, len(token))
        if letter == "Y" and week_year is not None:
            return _year_text(week_year + BE_OFFSET, len(token))
        if letter == "G":
            return ERA_WIDE if len(token) == 4 else ERA_ABBREVIATED
        return token

    return _PATTERN_TOKEN.sub(replace, pattern)


def to_buddhist_week_label(label):
    """``W1 2026`` → ``W1 2569``, for the week group labels of the core."""
    match = _WEEK_LABEL.fullmatch(label) if isinstance(label, str) else None
    if not match:
        return label
    return f"{match.group(1)}{int(match.group(2)) + BE_OFFSET:04d}"


def _is_buddhist_locale(locale):
    try:
        return str(babel.Locale.parse(locale)) == BUDDHIST_LANG
    except (TypeError, ValueError, babel.UnknownLocaleError):
        return False


def _wrap(core_format, named_format):
    """Babel ``format_date``/``format_datetime`` with B.E. years when active.

    :param bool named_format: expand a named format (``medium``, ...) to the
        locale pattern; else babel's own named path runs, and it calls the
        (wrapped) ``format_date`` for the date part.
    """
    signature = inspect.signature(core_format)

    def format_buddhist_era(*args, **kwargs):
        if not _ACTIVE.get():
            return core_format(*args, **kwargs)
        arguments = signature.bind(*args, **kwargs)
        arguments.apply_defaults()
        params = arguments.arguments
        locale = params["locale"]
        pattern = params["format"]
        if not isinstance(pattern, str) or not _is_buddhist_locale(locale):
            return core_format(*args, **kwargs)
        if pattern in NAMED_FORMATS:
            if not named_format:
                return core_format(*args, **kwargs)
            pattern = babel.dates.get_date_format(pattern, locale=locale).pattern

        def ce_year(field):
            # The year as the core prints it: in the value's time zone
            return int(core_format(**dict(params, format=field)))

        week_year = ce_year("YYYY") if "Y" in pattern else None
        params["format"] = to_buddhist_pattern(pattern, ce_year("yyyy"), week_year)
        return core_format(**params)

    format_buddhist_era.buddhist_era_core = core_format
    return format_buddhist_era


def _install():
    for name, named_format in (("format_date", True), ("format_datetime", False)):
        core_format = getattr(babel.dates, name)
        if not hasattr(core_format, "buddhist_era_core"):
            setattr(babel.dates, name, _wrap(core_format, named_format))


_install()
