/** @odoo-module **/
/* global QUnit */

/*
 * Regression tests: a birthdate of 29 Feb in a leap year (e.g. 29/02/2503 B.E.
 * = 1960-02-29 C.E.) must not be clamped to 28 Feb.
 *
 * B.E. year = C.E. year + 543 and 543 is not a multiple of 4, so the B.E. year
 * of a C.E. leap year is never itself a Gregorian leap year. Doing date math
 * such as `date.plus({year: 543})` on 1960-02-29 gives 2503-02-28 (luxon
 * clamps to the last valid day), which then gets parsed back and saved.
 */

import {
    click,
    clickSave,
    editInput,
    getFixture,
    patchWithCleanup,
    triggerEvent,
} from "@web/../tests/helpers/utils";
import {makeView, setupViewRegistries} from "@web/../tests/views/helpers";
import {makeFakeLocalizationService} from "@web/../tests/helpers/mock_services";
import {registry} from "@web/core/registry";
import {session} from "@web/session";
import {
    buddhistToCommonText,
    toBuddhistFormat,
} from "@l10n_th_web_buddhist_calendar/core/l10n/buddhist_dates.esm";

/* eslint-disable */
const {Settings} = luxon;
const moment = window.moment;
/* eslint-enable */

let serverData = null;
let target = null;
let originalLocale = null;

QUnit.module("l10n_th_web_buddhist_calendar", (hooks) => {
    hooks.beforeEach(() => {
        target = getFixture();
        serverData = {
            models: {
                patient: {
                    fields: {
                        birthdate: {string: "Birthdate", type: "date"},
                    },
                    records: [{id: 1, birthdate: "1960-02-29"}],
                },
            },
        };
        setupViewRegistries();
        registry
            .category("services")
            .add(
                "localization",
                makeFakeLocalizationService({dateFormat: "dd/MM/yyyy"}),
                {
                    force: true,
                }
            );
        patchWithCleanup(session.user_context, {lang: "th_TH"});
        // Production loads the Thai moment locale; the test bundle does not.
        if (!moment.localeData("th-TH")) {
            const current = moment.locale();
            moment.defineLocale("th-TH", {parentLocale: "en"});
            moment.locale(current);
        }
        originalLocale = Settings.defaultLocale;
        Settings.defaultLocale = "th-TH";
    });
    hooks.afterEach(() => {
        Settings.defaultLocale = originalLocale;
    });

    QUnit.module("Leap day (29 Feb) birthdate");

    QUnit.test("readonly: 1960-02-29 is displayed as 29/02/2503", async (assert) => {
        await makeView({
            type: "form",
            resModel: "patient",
            resId: 1,
            serverData,
            arch: `<form><field name="birthdate" readonly="1"/></form>`,
        });
        assert.strictEqual(
            target.querySelector(".o_field_date span").textContent.trim(),
            "29/02/2503"
        );
    });

    QUnit.test(
        "edit: 1960-02-29 is displayed as 29/02/2503 in the input",
        async (assert) => {
            await makeView({
                type: "form",
                resModel: "patient",
                resId: 1,
                serverData,
                arch: `<form><field name="birthdate"/></form>`,
            });
            assert.strictEqual(
                target.querySelector(".o_field_date input.o_datepicker_input").value,
                "29/02/2503"
            );
        }
    );

    QUnit.test(
        "edit: focus + change on untouched input keeps 1960-02-29",
        async (assert) => {
            await makeView({
                type: "form",
                resModel: "patient",
                resId: 1,
                serverData,
                arch: `<form><field name="birthdate"/></form>`,
                mockRPC(route, args) {
                    if (args.method === "write") {
                        assert.step(`write ${args.args[1].birthdate}`);
                    }
                },
            });
            const input = target.querySelector(
                ".o_field_date input.o_datepicker_input"
            );
            await triggerEvent(input, null, "change");
            await clickSave(target);
            // Nothing was edited, so no write must happen (or it must keep the 29th)
            assert.verifySteps([]);
        }
    );

    QUnit.test("edit: typing 29/02/2503 saves 1960-02-29", async (assert) => {
        await makeView({
            type: "form",
            resModel: "patient",
            resId: 1,
            serverData: {
                models: {
                    patient: {
                        ...serverData.models.patient,
                        records: [{id: 1, birthdate: "1960-01-01"}],
                    },
                },
            },
            arch: `<form><field name="birthdate"/></form>`,
            mockRPC(route, args) {
                if (args.method === "write") {
                    assert.step(`write ${args.args[1].birthdate}`);
                }
            },
        });
        await editInput(target, ".o_field_date input.o_datepicker_input", "29/02/2503");
        await clickSave(target);
        assert.verifySteps(["write 1960-02-29"]);
    });

    QUnit.test("list: 1960-02-29 is displayed as 29/02/2503", async (assert) => {
        await makeView({
            type: "list",
            resModel: "patient",
            serverData,
            arch: `<tree><field name="birthdate"/></tree>`,
        });
        assert.strictEqual(
            target.querySelector(".o_data_cell[name=birthdate]").textContent.trim(),
            "29/02/2503"
        );
    });

    QUnit.test("picker: clicking 29 in Feb 2503 saves 1960-02-29", async (assert) => {
        await makeView({
            type: "form",
            resModel: "patient",
            resId: 1,
            serverData: {
                models: {
                    patient: {
                        ...serverData.models.patient,
                        records: [{id: 1, birthdate: "1960-02-01"}],
                    },
                },
            },
            arch: `<form><field name="birthdate"/></form>`,
            mockRPC(route, args) {
                if (args.method === "write") {
                    assert.step(`write ${args.args[1].birthdate}`);
                }
            },
        });
        await click(target, ".o_datepicker .o_datepicker_input");
        await click(document.body, ".day[data-day*='/29/']");
        assert.strictEqual(
            target.querySelector(".o_datepicker_input").value,
            "29/02/2503"
        );
        await clickSave(target);
        assert.verifySteps(["write 1960-02-29"]);
    });

    QUnit.module("Buddhist date helpers");

    QUnit.test("toBuddhistFormat prints the B.E. year as a literal", (assert) => {
        assert.strictEqual(toBuddhistFormat("dd/MM/yyyy", 1960), "dd/MM/'2503'");
        assert.strictEqual(toBuddhistFormat("dd/MM/yy", 1960), "dd/MM/'03'");
        assert.strictEqual(
            toBuddhistFormat("yyyy 'year' MM", 1960),
            "'2503' 'year' MM"
        );
    });

    QUnit.test("buddhistToCommonText converts the typed B.E. year", (assert) => {
        assert.strictEqual(buddhistToCommonText("29/02/2503"), "29/02/1960");
        assert.strictEqual(
            buddhistToCommonText("29/02/2503 10:30:00"),
            "29/02/1960 10:30:00"
        );
        assert.strictEqual(buddhistToCommonText("+1d"), "+1d");
    });
});
