/** @odoo-module **/

/*
 * Buddhist Era (B.E.) years for Thai users, at one seam per direction.
 *
 * Every date the user reads or types goes through the user's date formats
 * (`localization.dateFormat` / `dateTimeFormat`), and every value sent to the
 * server goes through fixed formats (`serializeDate`, `toISO`, "yyyy-MM-dd",
 * ...). So the service below tags the user's formats with an empty quoted
 * literal (`''`): luxon prints and parses nothing for it, so a tagged format
 * behaves exactly like the original one, but it can be recognised.
 *
 * - Output: `DateTime#toFormat` prints the B.E. year for a tagged format.
 * - Input: `DateTime.fromFormat` turns the typed B.E. year back into C.E.
 *   before parsing.
 *
 * Fixed formats are never tagged, so serialized values stay C.E. Nothing is
 * tagged unless the user's language is Thai.
 */

import {localization} from "@web/core/l10n/localization";
import {registry} from "@web/core/registry";

const {DateTime} = luxon;

export const BE_OFFSET = 543;
export const BUDDHIST_LANG = "th_TH";
export const BE_TAG = "''";

/** Whether the B.E. conversion is on; set by the service. */
export const buddhistCalendar = {active: false};

/** Format tokens that do not match digits when parsing. */
const NON_NUMERIC_TOKEN = /^(M{3,}|L{3,}|c{3,}|E+|a+|z+|Z+)$/;

/**
 * @param {unknown} format
 * @returns {Boolean}
 */
export function isTaggedFormat(format) {
    return typeof format === "string" && format.includes(BE_TAG);
}

/**
 * @param {String} format
 * @returns {String}
 */
export function tagFormat(format) {
    return typeof format !== "string" || isTaggedFormat(format)
        ? format
        : `${format}${BE_TAG}`;
}

/**
 * Add 543 to every four-digit year of an already formatted text, e.g. a title
 * "กุมภาพันธ์ 1960" or a range "1959 - 1970".
 *
 * @param {String} text
 * @returns {String}
 */
export function toBuddhistYears(text) {
    return typeof text === "string"
        ? text.replace(/(?<!\d)\d{4}(?!\d)/g, (year) =>
              String(Number(year) + BE_OFFSET)
          )
        : text;
}

/**
 * Turn a luxon format into one that prints the B.E. year as literal text.
 *
 * Never shift the date itself (`date.plus({years: 543})`): 543 is not a
 * multiple of 4, so the B.E. year of a leap year is never a Gregorian leap
 * year and luxon would clamp 29 Feb to 28 Feb.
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
 * @param {String} digits a typed B.E. year
 * @returns {String} the C.E. year
 */
function toCommonYearDigits(digits) {
    if (digits.length <= 2) {
        // Two-digit year: 543 ends in 43
        const year = (Number(digits) + 100 - (BE_OFFSET % 100)) % 100;
        return String(year).padStart(digits.length, "0");
    }
    return String(Number(digits) - BE_OFFSET);
}

/**
 * Convert the B.E. year typed by the user to C.E. *before* parsing, so that
 * "29/02/2503" becomes "29/02/1960" (a valid date) instead of being parsed as
 * the invalid Gregorian date 2503-02-29.
 *
 * The year is found from the format: the n-th group of digits for the n-th
 * numeric token, or, for the digits-only formats the web client derives when
 * the user types no separator ("ddMMyyyy"), the position of the year token.
 *
 * @param {String} text
 * @param {String} format luxon format the text is parsed with
 * @returns {String}
 */
export function toCommonYearText(text, format) {
    const plainFormat = format.replace(/'[^']*'/g, " ");
    if (/^[a-zA-Z]+$/.test(plainFormat)) {
        const token = /y+/.exec(plainFormat);
        const year = token && text.substr(token.index, token[0].length);
        if (!token || !/^\d+$/.test(text) || year.length !== token[0].length) {
            return text;
        }
        return (
            text.slice(0, token.index) +
            toCommonYearDigits(year) +
            text.slice(token.index + year.length)
        );
    }
    const tokens = plainFormat
        .split(/[^a-zA-Z]+/)
        .filter(Boolean)
        .filter((token) => !NON_NUMERIC_TOKEN.test(token));
    const yearIndex = tokens.findIndex((token) => token.startsWith("y"));
    if (yearIndex < 0) {
        return text;
    }
    let index = -1;
    return text.replace(/\d+/g, (digits) =>
        ++index === yearIndex ? toCommonYearDigits(digits) : digits
    );
}

/**
 * @param {unknown} format
 * @returns {Boolean} whether `format` is one the web client derives from a
 *  user format for a value typed without separators
 */
function isDigitsOnlyFormat(format) {
    return (
        typeof format === "string" && /^[a-zA-Z]+$/.test(format) && format.includes("y")
    );
}

const toFormat = DateTime.prototype.toFormat;
DateTime.prototype.toFormat = function (format, options) {
    const isBuddhist =
        buddhistCalendar.active && this.isValid && isTaggedFormat(format);
    return toFormat.call(
        this,
        isBuddhist ? toBuddhistFormat(format, this.year) : format,
        options
    );
};

const fromFormat = DateTime.fromFormat;
DateTime.fromFormat = function (text, format, options) {
    const isBuddhist =
        buddhistCalendar.active &&
        typeof text === "string" &&
        (isTaggedFormat(format) || isDigitsOnlyFormat(format));
    return fromFormat.call(
        this,
        isBuddhist ? toCommonYearText(text, format) : text,
        format,
        options
    );
};

export const buddhistCalendarService = {
    dependencies: ["localization"],
    start() {
        buddhistCalendar.active = localization.code === BUDDHIST_LANG;
        if (buddhistCalendar.active) {
            localization.dateFormat = tagFormat(localization.dateFormat);
            localization.dateTimeFormat = tagFormat(localization.dateTimeFormat);
        }
        return buddhistCalendar;
    },
};

registry
    .category("services")
    .add("l10n_th_web_buddhist_calendar", buddhistCalendarService);
