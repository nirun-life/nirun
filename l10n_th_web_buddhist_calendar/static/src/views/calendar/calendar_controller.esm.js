/** @odoo-module **/

import {buddhistCalendar, toBuddhistYears} from "../../core/l10n/buddhist_calendar.esm";
import {CalendarController} from "@web/views/calendar/calendar_controller";
import {patch} from "@web/core/utils/patch";

/**
 * @param {String} text
 * @returns {String}
 */
function toDisplayYears(text) {
    return buddhistCalendar.active ? toBuddhistYears(text) : text;
}

/*
 * The calendar headers print years with `DateTime#year` and fixed formats,
 * not with a user format.
 */
patch(CalendarController.prototype, {
    get currentDate() {
        return toDisplayYears(super.currentDate);
    },
    get currentYear() {
        return toDisplayYears(super.currentYear);
    },
    get dayHeader() {
        return toDisplayYears(super.dayHeader);
    },
    get weekHeader() {
        return toDisplayYears(super.weekHeader);
    },
    get currentMonth() {
        return toDisplayYears(super.currentMonth);
    },
});
