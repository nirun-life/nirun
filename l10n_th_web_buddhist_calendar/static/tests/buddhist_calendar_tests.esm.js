/** @odoo-module **/
/* global QUnit */

import {
    BE_TAG,
    buddhistCalendar,
    buddhistCalendarService,
    toBuddhistFormat,
    toBuddhistYears,
    toCommonYearText,
} from "@l10n_th_web_buddhist_calendar/core/l10n/buddhist_calendar.esm";
import {
    click,
    clickSave,
    editInput,
    getFixture,
    patchTimeZone,
    patchWithCleanup,
} from "@web/../tests/helpers/utils";
import {
    formatDate,
    formatDateTime,
    parseDate,
    serializeDate,
    serializeDateTime,
} from "@web/core/l10n/dates";
import {
    getPickerCell,
    zoomOut,
} from "@web/../tests/core/datetime/datetime_test_helpers";
import {makeView, setupViewRegistries} from "@web/../tests/views/helpers";
import {Message} from "@mail/core/common/message";
import {localization} from "@web/core/l10n/localization";
import {makeFakeLocalizationService} from "@web/../tests/helpers/mock_services";
import {registry} from "@web/core/registry";

const {DateTime} = luxon;

let serverData = null;
let target = null;

/**
 * Start the localization service for `code` and the B.E. service after it.
 *
 * @param {String} code
 */
function setupLocalization(code) {
    const services = registry.category("services");
    services.add(
        "localization",
        makeFakeLocalizationService({
            code,
            dateFormat: "dd/MM/yyyy",
            dateTimeFormat: "dd/MM/yyyy HH:mm:ss",
        }),
        {force: true}
    );
    services.add("l10n_th_web_buddhist_calendar", buddhistCalendarService, {
        force: true,
    });
}

/**
 * @param {Object} params
 * @returns {Promise}
 */
function makeForm(params) {
    return makeView({
        type: "form",
        resModel: "patient",
        resId: 1,
        serverData,
        ...params,
    });
}

QUnit.module("l10n_th_web_buddhist_calendar", (hooks) => {
    hooks.beforeEach(() => {
        target = getFixture();
        serverData = {
            models: {
                patient: {
                    fields: {
                        birthdate: {string: "Birthdate", type: "date"},
                        visit: {string: "Visit", type: "datetime"},
                    },
                    records: [
                        {id: 1, birthdate: "1960-02-29", visit: "2025-06-15 03:30:00"},
                    ],
                },
            },
        };
        setupViewRegistries();
        patchTimeZone(420);
        patchWithCleanup(buddhistCalendar, {active: false});
    });

    QUnit.module("Thai user", (thaiHooks) => {
        thaiHooks.beforeEach(() => setupLocalization("th_TH"));

        QUnit.test("readonly: 1960-02-29 is shown as 29/02/2503", async (assert) => {
            await makeForm({
                arch: `<form><field name="birthdate" readonly="1"/></form>`,
            });
            assert.strictEqual(
                target.querySelector(".o_field_date span").textContent.trim(),
                "29/02/2503"
            );
        });

        QUnit.test(
            "edit: the input shows 29/02/2503 and saving untouched keeps it",
            async (assert) => {
                await makeForm({
                    arch: `<form><field name="birthdate"/><field name="visit"/></form>`,
                    mockRPC(route, args) {
                        if (args.method === "web_save") {
                            assert.step(JSON.stringify(args.args[1]));
                        }
                    },
                });
                assert.strictEqual(
                    target.querySelector(".o_field_date input").value,
                    "29/02/2503"
                );
                assert.strictEqual(
                    target.querySelector(".o_field_datetime input").value,
                    "15/06/2568 10:30:00"
                );
                await editInput(target, ".o_field_date input", "29/02/2503");
                await clickSave(target);
                assert.verifySteps([]);
            }
        );

        QUnit.test(
            "edit: typing 2568 stores 2025, typing 29/02/2503 stores 1960-02-29",
            async (assert) => {
                await makeForm({
                    arch: `<form><field name="birthdate"/><field name="visit"/></form>`,
                    mockRPC(route, args) {
                        if (args.method === "web_save") {
                            assert.step(JSON.stringify(args.args[1]));
                        }
                    },
                });
                await editInput(target, ".o_field_date input", "15/06/2568");
                assert.strictEqual(
                    target.querySelector(".o_field_date input").value,
                    "15/06/2568"
                );
                await editInput(
                    target,
                    ".o_field_datetime input",
                    "01/01/2568 07:00:00"
                );
                await clickSave(target);
                await editInput(target, ".o_field_date input", "29/02/2503");
                await clickSave(target);
                assert.verifySteps([
                    JSON.stringify({
                        birthdate: "2025-06-15",
                        visit: "2025-01-01 00:00:00",
                    }),
                    JSON.stringify({birthdate: "1960-02-29"}),
                ]);
                assert.strictEqual(
                    target.querySelector(".o_field_date input").value,
                    "29/02/2503"
                );
            }
        );

        QUnit.test("edit: a B.E. year typed without separators", async (assert) => {
            await makeForm({
                arch: `<form><field name="birthdate"/></form>`,
                mockRPC(route, args) {
                    if (args.method === "web_save") {
                        assert.step(args.args[1].birthdate);
                    }
                },
            });
            await editInput(target, ".o_field_date input", "01032503");
            await clickSave(target);
            assert.verifySteps(["1960-03-01"]);
        });

        QUnit.test(
            "picker: B.E. titles and years, picking 29 Feb 2503 stores 1960-02-29",
            async (assert) => {
                serverData.models.patient.records[0].birthdate = "1960-02-01";
                await makeForm({
                    arch: `<form><field name="birthdate"/></form>`,
                    mockRPC(route, args) {
                        if (args.method === "web_save") {
                            assert.step(args.args[1].birthdate);
                        }
                    },
                });
                await click(target, ".o_field_date input");
                assert.ok(
                    target.querySelector(".o_zoom_out").textContent.includes("2503")
                );
                await zoomOut();
                assert.strictEqual(
                    target.querySelector(".o_zoom_out").textContent.trim(),
                    "2503"
                );
                await zoomOut();
                const labels = [...target.querySelectorAll(".o_date_item_cell")].map(
                    (cell) => cell.textContent.trim()
                );
                assert.ok(labels.includes("2503"), labels.join(","));
                assert.notOk(labels.includes("1960"), labels.join(","));
                await click(getPickerCell("2503"));
                await click(getPickerCell(/^(ก\.พ\.|Feb)/));
                await click(getPickerCell("29"));
                assert.strictEqual(
                    target.querySelector(".o_field_date input").value,
                    "29/02/2503"
                );
                await clickSave(target);
                assert.verifySteps(["1960-02-29"]);
            }
        );

        QUnit.test("list shows B.E. years", async (assert) => {
            await makeView({
                type: "list",
                resModel: "patient",
                serverData,
                arch: `<tree><field name="birthdate"/><field name="visit"/></tree>`,
            });
            assert.strictEqual(
                target.querySelector(".o_data_cell[name=birthdate]").textContent,
                "29/02/2503"
            );
            assert.strictEqual(
                target.querySelector(".o_data_cell[name=visit]").textContent,
                "15/06/2568 10:30:00"
            );
        });

        QUnit.test("kanban shows B.E. years", async (assert) => {
            await makeView({
                type: "kanban",
                resModel: "patient",
                serverData,
                arch: `<kanban><field name="birthdate"/><templates><t t-name="kanban-box">
                    <div><span class="o_bd" t-esc="record.birthdate.value"/><field name="visit"/></div>
                </t></templates></kanban>`,
            });
            const card = target.querySelector(".o_kanban_record");
            assert.strictEqual(card.querySelector(".o_bd").textContent, "29/02/2503");
            assert.ok(
                card.textContent.includes("15/06/2568 10:30:00"),
                card.textContent
            );
        });

        QUnit.test("mail tracking values show B.E. years", async (assert) => {
            await makeForm({arch: `<form><field name="birthdate"/></form>`});
            const {formatTracking} = Message.prototype;
            assert.strictEqual(
                formatTracking("date", {value: "1960-02-29"}),
                "29/02/2503"
            );
            assert.strictEqual(
                formatTracking("datetime", {value: "2025-06-15 03:30:00"}),
                "15/06/2568 10:30:00"
            );
        });

        QUnit.test("serialized values stay C.E.", async (assert) => {
            await makeForm({arch: `<form><field name="birthdate"/></form>`});
            assert.ok(localization.dateFormat.endsWith(BE_TAG));
            const date = DateTime.fromISO("1960-02-29");
            assert.strictEqual(serializeDate(date), "1960-02-29");
            assert.strictEqual(
                serializeDateTime(DateTime.fromISO("2025-06-15T10:30:00")),
                "2025-06-15 03:30:00"
            );
            assert.strictEqual(date.toFormat("yyyy-MM-dd"), "1960-02-29");
            assert.strictEqual(
                DateTime.fromFormat("2025-06-15", "yyyy-MM-dd").year,
                2025
            );
            assert.strictEqual(formatDate(date), "29/02/2503");
            assert.strictEqual(
                formatDateTime(DateTime.fromISO("2025-12-31T20:00:00", {zone: "utc"})),
                "01/01/2569 03:00:00"
            );
            assert.strictEqual(parseDate("29/02/2503").toISODate(), "1960-02-29");
        });
    });

    QUnit.module("English user", (englishHooks) => {
        englishHooks.beforeEach(() => setupLocalization("en_US"));

        QUnit.test("C.E. years are shown and stored", async (assert) => {
            await makeForm({
                arch: `<form><field name="birthdate"/></form>`,
                mockRPC(route, args) {
                    if (args.method === "web_save") {
                        assert.step(args.args[1].birthdate);
                    }
                },
            });
            assert.strictEqual(
                target.querySelector(".o_field_date input").value,
                "29/02/1960"
            );
            assert.notOk(localization.dateFormat.includes(BE_TAG));
            await click(target, ".o_field_date input");
            assert.ok(target.querySelector(".o_zoom_out").textContent.includes("1960"));
            await editInput(target, ".o_field_date input", "15/06/2025");
            await clickSave(target);
            assert.verifySteps(["2025-06-15"]);
        });
    });

    QUnit.module("Helpers");

    QUnit.test("toBuddhistFormat prints the B.E. year as a literal", (assert) => {
        assert.strictEqual(toBuddhistFormat("dd/MM/yyyy", 1960), "dd/MM/'2503'");
        assert.strictEqual(toBuddhistFormat("dd/MM/yy", 1960), "dd/MM/'03'");
        assert.strictEqual(
            toBuddhistFormat("yyyy 'year' MM''", 1960),
            "'2503' 'year' MM''"
        );
    });

    QUnit.test("toCommonYearText converts the typed B.E. year", (assert) => {
        assert.strictEqual(
            toCommonYearText("29/02/2503", "dd/MM/yyyy''"),
            "29/02/1960"
        );
        assert.strictEqual(toCommonYearText("1/3/2503", "d/M/y''"), "1/3/1960");
        assert.strictEqual(
            toCommonYearText("29/02/2503 10:30:00", "dd/MM/yyyy'' HH:mm:ss"),
            "29/02/1960 10:30:00"
        );
        assert.strictEqual(
            toCommonYearText("2503-02-29", "yyyy-MM-dd''"),
            "1960-02-29"
        );
        assert.strictEqual(
            toCommonYearText("29 ก.พ. 2503", "dd MMM yyyy''"),
            "29 ก.พ. 1960"
        );
        assert.strictEqual(toCommonYearText("29022503", "ddMMyyyy"), "29021960");
        assert.strictEqual(toCommonYearText("290203", "ddMMyy"), "290260");
        assert.strictEqual(toCommonYearText("+1d", "dd/MM/yyyy''"), "+1d");
    });

    QUnit.test("toBuddhistYears", (assert) => {
        assert.strictEqual(toBuddhistYears("1959 - 1970"), "2502 - 2513");
        assert.strictEqual(toBuddhistYears("กุมภาพันธ์ 1960"), "กุมภาพันธ์ 2503");
        assert.strictEqual(toBuddhistYears("29"), "29");
    });
});
