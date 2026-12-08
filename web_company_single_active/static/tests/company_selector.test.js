/* Copyright (c) 2026 NSTDA */

import "@web_company_single_active/js/company_selector.esm";
import {beforeEach, describe, expect, test} from "@odoo/hoot";
import {
    contains,
    getService,
    mountWithCleanup,
    patchWithCleanup,
    serverState,
} from "@web/../tests/web_test_helpers";
import {SwitchCompanyMenu} from "@web/webclient/switch_company_menu/switch_company_menu";
import {cookie} from "@web/core/browser/cookie";

describe.current.tags("desktop");

/**
 * Mount the switcher and open it; each change of the active companies (the
 * "cids" cookie) is a step.
 */
async function openMenu() {
    patchWithCleanup(cookie, {
        set(key, value) {
            if (key === "cids") {
                expect.step(value);
            }
            return super.set(key, value);
        },
    });
    await mountWithCleanup(SwitchCompanyMenu);
    await contains(".dropdown-toggle").click();
}

// Rows of the menu, in order
const ROWS = ["Hermit", "Herman's", "Heroes TM", "Hercules", "Hulk"];

const logInto = (name) => contains(`.log_into:eq(${ROWS.indexOf(name)})`).click();

beforeEach(() => {
    /**
     *   Hermit
     *   Herman's
     *   Heroes TM
     *      Hercules
     *      Hulk
     */
    serverState.companies = [
        {id: 3, name: "Hermit", sequence: 1, parent_id: false, child_ids: []},
        {id: 2, name: "Herman's", sequence: 2, parent_id: false, child_ids: []},
        {id: 1, name: "Heroes TM", sequence: 3, parent_id: false, child_ids: [4, 5]},
        {id: 4, name: "Hercules", sequence: 4, parent_id: 1, child_ids: []},
        {id: 5, name: "Hulk", sequence: 5, parent_id: 1, child_ids: []},
    ];
});

test("log into a company with branches: only that company", async () => {
    await openMenu();
    expect.verifySteps(["3"]);
    expect(getService("company").activeCompanyIds).toEqual([3]);

    // Upstream: 1-4-5 (the branches of Heroes TM too)
    await logInto("Heroes TM");
    expect(".dropdown-menu").toHaveCount(0, {message: "dropdown is closed"});
    expect.verifySteps(["1"]);
});

test("log into a branch: only that branch", async () => {
    await openMenu();
    expect.verifySteps(["3"]);

    await logInto("Hercules");
    expect.verifySteps(["4"]);
});

test("log into a company without branches: only that company", async () => {
    await openMenu();
    expect.verifySteps(["3"]);

    await logInto("Herman's");
    expect.verifySteps(["2"]);
});

test("several active companies: log into one keeps only it", async () => {
    cookie.set("cids", "3-1-4-5");
    await openMenu();
    expect.verifySteps(["3-1-4-5"]);
    expect(getService("company").activeCompanyIds).toEqual([3, 1, 4, 5]);

    // Upstream: 2-3-1-4-5 (the other selected companies stay active)
    await logInto("Herman's");
    expect.verifySteps(["2"]);
});
