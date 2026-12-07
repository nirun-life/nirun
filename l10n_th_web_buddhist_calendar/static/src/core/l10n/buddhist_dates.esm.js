/** @odoo-module **/

import {localization} from "@web/core/l10n/localization";

export const BE_OFFSET = 543;

/**
 * Whether the date should be displayed in the Buddhist Era.
 *
 * @param {DateTime|false} date
 * @returns {Boolean}
 */
export function isBuddhistDate(date) {
    return Boolean(date) && date.locale === "th-TH";
}

/**
 * Turn a luxon format into one that prints the B.E. year as literal text.
 *
 * Never shift the date itself (`date.plus({years: 543})`): B.E. = C.E. + 543 and
 * 543 is not a multiple of 4, so the B.E. year of a leap year is never a
 * Gregorian leap year and luxon would clamp 29 Feb to 28 Feb.
 *
 * @param {String} format luxon format, e.g. "dd/MM/yyyy"
 * @param {Number} ceYear the C.E. year of the date being formatted
 * @returns {String}
 */
export function toBuddhistFormat(format, ceYear) {
    const beYear = String(ceYear + BE_OFFSET);
    return format
        .split(/('[^']*')/)
        .map((part, i) =>
            // Odd parts are already quoted literals
            i % 2
                ? part
                : part.replace(/y+/g, (token) =>
                      token.length === 2 ? `'${beYear.slice(-2)}'` : `'${beYear}'`
                  )
        )
        .join("");
}

/**
 * Formatting options that print `value` with a B.E. year.
 *
 * @param {DateTime|false} value
 * @param {"date"|"datetime"} type
 * @param {Object} [options] options for formatDate / formatDateTime
 * @returns {Object}
 */
export function buddhistFormatOptions(value, type, options = {}) {
    if (!isBuddhistDate(value)) {
        return options;
    }
    const isDateTime = type === "datetime";
    const format =
        options.format ||
        (isDateTime ? localization.dateTimeFormat : localization.dateFormat);
    // FormatDateTime prints in the user's zone, so take the year from there
    const ceYear = isDateTime ? value.setZone("default").year : value.year;
    return {...options, format: toBuddhistFormat(format, ceYear)};
}

/**
 * Convert the B.E. year typed by the user to C.E. *before* parsing, so that
 * "29/02/2503" becomes "29/02/1960" (a valid date) instead of being parsed as
 * the invalid Gregorian date 2503-02-29.
 *
 * @param {String} text
 * @returns {String}
 */
export function buddhistToCommonText(text) {
    return text.replace(/\d{4}/, (year) => String(Number(year) - BE_OFFSET));
}
