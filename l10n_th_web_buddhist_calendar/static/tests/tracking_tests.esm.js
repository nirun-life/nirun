/** @odoo-module **/
/* global QUnit */

import {patchWithCleanup} from "@web/../tests/helpers/utils";
import {session} from "@web/session";
import {start} from "@mail/../tests/helpers/test_utils";
import {toBuddhistYears} from "@l10n_th_web_buddhist_calendar/core/l10n/buddhist_dates.esm";

/**
 * @param {Object} messaging
 * @returns {Object} the old and new values of a date and a datetime tracking
 */
function insertTrackings(messaging) {
    const message = messaging.models.Message.insert({
        id: 1,
        trackingValues: [
            {
                id: 1,
                changedField: "Birthdate",
                oldValue: {fieldType: "date", value: false},
                newValue: {fieldType: "date", value: "1960-02-29"},
            },
            {
                id: 2,
                changedField: "Visit",
                oldValue: {fieldType: "datetime", value: "2024-02-29 03:30:00"},
                newValue: {fieldType: "char", value: "1960"},
            },
        ],
    });
    const [birthdate, visit] = message.trackingValues;
    return {birthdate, visit};
}

QUnit.module("l10n_th_web_buddhist_calendar", () => {
    QUnit.module("Mail tracking values");

    QUnit.test("a Thai user sees B.E. years, 29 Feb is kept", async (assert) => {
        const {messaging} = await start();
        patchWithCleanup(session.user_context, {lang: "th_TH"});
        const {birthdate, visit} = insertTrackings(messaging);
        const date = birthdate.newValue.formattedValue;
        assert.ok(date.includes("2503") && date.includes("29"), date);
        assert.notOk(date.includes("1960"), date);
        assert.strictEqual(birthdate.oldValue.formattedValue, "");
        const datetime = visit.oldValue.formattedValue;
        assert.ok(datetime.includes("2567") && datetime.includes("29"), datetime);
        // Only dates are converted
        assert.strictEqual(visit.newValue.formattedValue, "1960");
    });

    QUnit.test("an English user keeps C.E. years", async (assert) => {
        const {messaging} = await start();
        patchWithCleanup(session.user_context, {lang: "en_US"});
        const {birthdate} = insertTrackings(messaging);
        const date = birthdate.newValue.formattedValue;
        assert.ok(date.includes("1960") && date.includes("29"), date);
    });

    QUnit.test("toBuddhistYears", (assert) => {
        assert.strictEqual(toBuddhistYears("29/02/1960 10:30:00"), "29/02/2503 10:30:00");
        assert.strictEqual(toBuddhistYears("1959 - 1970"), "2502 - 2513");
        assert.strictEqual(toBuddhistYears("10:30"), "10:30");
    });
});
