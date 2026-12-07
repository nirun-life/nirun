import {
    BE_TAG,
    toBuddhistFormat,
    toBuddhistYears,
    toCommonYearText,
} from "@l10n_th_web_buddhist_calendar/core/l10n/buddhist_calendar.esm";
import {
    beforeEach,
    describe,
    expect,
    mockTimeZone,
    queryAllTexts,
    queryOne,
    test,
} from "@odoo/hoot";
import {
    clickSave,
    contains,
    defineModels,
    defineParams,
    fieldInput,
    fields,
    makeMockEnv,
    models,
    mountView,
    onRpc,
    serverState,
} from "@web/../tests/web_test_helpers";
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
import {Message} from "@mail/core/common/message";
import {defineMailModels} from "@mail/../tests/mail_test_helpers";
import {localization} from "@web/core/l10n/localization";

const {DateTime} = luxon;

describe.current.tags("desktop");

class Patient extends models.Model {
    _name = "patient";

    birthdate = fields.Date({string: "Birthdate"});
    visit = fields.Datetime({string: "Visit"});

    _records = [{id: 1, birthdate: "1960-02-29", visit: "2025-06-15 03:30:00"}];
}

defineMailModels();
defineModels([Patient]);

/**
 * @param {String} lang
 */
function setupLang(lang) {
    serverState.lang = lang;
    defineParams({lang_parameters: {date_format: "%d/%m/%Y", time_format: "%H:%M:%S"}});
}

function mountForm(
    arch = `<form><field name="birthdate"/><field name="visit"/></form>`
) {
    return mountView({type: "form", resModel: "patient", resId: 1, arch});
}

/**
 * The field shows a button until it is focused, then an input.
 *
 * @param {String} name
 */
async function openInput(name) {
    await contains(`.o_field_widget[name='${name}'] button`).click();
}

beforeEach(() => mockTimeZone(7));

describe("Thai user", () => {
    beforeEach(() => setupLang("th_TH"));

    test("readonly: B.E. years, from Intl and from the numeric format", async () => {
        await mountForm(`<form>
            <field name="birthdate" readonly="1"/>
            <field name="visit" readonly="1" options="{'numeric': true}"/>
        </form>`);
        expect(".o_field_date span").toHaveText(/2503/);
        expect(".o_field_datetime span").toHaveText("15/06/2568 10:30:00");
    });

    test("edit: the input shows B.E., re-typing the same date changes nothing", async () => {
        onRpc("web_save", ({args}) => expect.step(args[1]));
        await mountForm();
        await openInput("birthdate");
        expect(".o_field_date input").toHaveValue("29/02/2503");
        await openInput("visit");
        expect(".o_field_datetime input").toHaveValue("15/06/2568 10:30:00");
        await openInput("birthdate");
        await fieldInput("birthdate").edit("29/02/2503");
        // The record is unchanged, so there is nothing to save
        expect(".o_form_button_save").not.toBeVisible();
        expect.verifySteps([]);
    });

    test("edit: typing 2568 stores 2025, typing 29/02/2503 stores 1960-02-29", async () => {
        onRpc("web_save", ({args}) => expect.step(args[1]));
        await mountForm(`<form>
            <field name="birthdate" options="{'numeric': true}"/><field name="visit"/>
        </form>`);
        await openInput("birthdate");
        await fieldInput("birthdate").edit("15/06/2568");
        expect(".o_field_date").toHaveText("15/06/2568");
        await openInput("visit");
        await fieldInput("visit").edit("01/01/2568 07:00:00");
        await clickSave();
        await openInput("birthdate");
        await fieldInput("birthdate").edit("29/02/2503");
        await clickSave();
        expect.verifySteps([
            {birthdate: "2025-06-15", visit: "2025-01-01 00:00:00"},
            {birthdate: "1960-02-29"},
        ]);
        expect(".o_field_date").toHaveText("29/02/2503");
    });

    test("edit: a B.E. year typed without separators", async () => {
        onRpc("web_save", ({args}) => expect.step(args[1].birthdate));
        await mountForm();
        await openInput("birthdate");
        await fieldInput("birthdate").edit("01032503");
        await clickSave();
        expect.verifySteps(["1960-03-01"]);
    });

    test("picker: B.E. titles and years, picking 29 Feb 2503 stores 1960-02-29", async () => {
        Patient._records[0].birthdate = "1960-02-01";
        onRpc("web_save", ({args}) => expect.step(args[1].birthdate));
        await mountForm(`<form><field name="birthdate"/></form>`);
        await openInput("birthdate");
        expect(".o_zoom_out").toHaveText(/2503/);
        await zoomOut();
        expect(".o_zoom_out").toHaveText("2503");
        await zoomOut();
        const labels = queryAllTexts(".o_date_item_cell");
        expect(labels).toInclude("2503");
        expect(labels).not.toInclude("1960");
        await contains(getPickerCell("2503")).click();
        await contains(getPickerCell("ก.พ.")).click();
        await contains(getPickerCell("29")).click();
        await clickSave();
        expect.verifySteps(["1960-02-29"]);
        await openInput("birthdate");
        expect(".o_field_date input").toHaveValue("29/02/2503");
    });

    test("list shows B.E. years", async () => {
        await mountView({
            type: "list",
            resModel: "patient",
            arch: `<list>
                <field name="birthdate"/>
                <field name="visit" options="{'numeric': true}"/>
            </list>`,
        });
        expect(".o_data_cell[name=birthdate]").toHaveText(/2503/);
        expect(".o_data_cell[name=visit]").toHaveText("15/06/2568 10:30:00");
    });

    test("kanban shows B.E. years", async () => {
        await mountView({
            type: "kanban",
            resModel: "patient",
            arch: `<kanban><templates><t t-name="card">
                <field name="birthdate" options="{'numeric': true}"/><field name="visit"/>
            </t></templates></kanban>`,
        });
        expect(".o_kanban_record:not(.o_kanban_ghost)").toHaveText(/29\/02\/2503/);
        expect(".o_kanban_record:not(.o_kanban_ghost)").toHaveText(/2568/);
    });

    test("mail tracking values show B.E. years", async () => {
        await makeMockEnv();
        const {formatTracking} = Message.prototype;
        expect(formatTracking({fieldType: "date"}, "1960-02-29")).toBe("29/02/2503");
        expect(formatTracking({fieldType: "datetime"}, "2025-06-15 03:30:00")).toBe(
            "15/06/2568 10:30:00"
        );
    });

    test("serialized values stay C.E.", async () => {
        await makeMockEnv();
        expect(localization.dateFormat.endsWith(BE_TAG)).toBe(true);
        const date = DateTime.fromISO("1960-02-29");
        expect(serializeDate(date)).toBe("1960-02-29");
        expect(serializeDateTime(DateTime.fromISO("2025-06-15T10:30:00"))).toBe(
            "2025-06-15 03:30:00"
        );
        expect(date.toFormat("yyyy-MM-dd")).toBe("1960-02-29");
        expect(DateTime.fromFormat("2025-06-15", "yyyy-MM-dd").year).toBe(2025);
        expect(formatDate(date)).toBe("29/02/2503");
        expect(
            formatDateTime(DateTime.fromISO("2025-12-31T20:00:00", {zone: "utc"}))
        ).toBe("01/01/2569 03:00:00");
        expect(parseDate("29/02/2503").toISODate()).toBe("1960-02-29");
    });
});

describe("English user", () => {
    beforeEach(() => setupLang("en_US"));

    test("C.E. years are shown and stored", async () => {
        onRpc("web_save", ({args}) => expect.step(args[1].birthdate));
        await mountForm(`<form><field name="birthdate"/></form>`);
        expect(".o_field_date button").toHaveText(/1960/);
        expect(localization.dateFormat).not.toInclude(BE_TAG);
        await openInput("birthdate");
        expect(".o_field_date input").toHaveValue("29/02/1960");
        expect(queryOne(".o_zoom_out").textContent).toInclude("1960");
        await fieldInput("birthdate").edit("15/06/2025");
        await clickSave();
        expect.verifySteps(["2025-06-15"]);
    });
});

describe("Helpers", () => {
    test("toBuddhistFormat prints the B.E. year as a literal", () => {
        expect(toBuddhistFormat("dd/MM/yyyy", 1960)).toBe("dd/MM/'2503'");
        expect(toBuddhistFormat("dd/MM/yy", 1960)).toBe("dd/MM/'03'");
        expect(toBuddhistFormat("yyyy 'year' MM''", 1960)).toBe("'2503' 'year' MM''");
    });

    test("toCommonYearText converts the typed B.E. year", () => {
        expect(toCommonYearText("29/02/2503", "dd/MM/yyyy''")).toBe("29/02/1960");
        expect(toCommonYearText("1/3/2503", "d/M/y''")).toBe("1/3/1960");
        expect(toCommonYearText("29/02/2503 10:30:00", "dd/MM/yyyy'' HH:mm:ss")).toBe(
            "29/02/1960 10:30:00"
        );
        expect(toCommonYearText("2503-02-29", "yyyy-MM-dd''")).toBe("1960-02-29");
        expect(toCommonYearText("29 ก.พ. 2503", "dd MMM yyyy''")).toBe("29 ก.พ. 1960");
        expect(toCommonYearText("29022503", "ddMMyyyy")).toBe("29021960");
        expect(toCommonYearText("290203", "ddMMyy")).toBe("290260");
        expect(toCommonYearText("+1d", "dd/MM/yyyy''")).toBe("+1d");
    });

    test("toBuddhistYears", () => {
        expect(toBuddhistYears("1959 - 1970")).toBe("2502 - 2513");
        expect(toBuddhistYears("กุมภาพันธ์ 1960")).toBe("กุมภาพันธ์ 2503");
        expect(toBuddhistYears("29")).toBe("29");
    });
});
