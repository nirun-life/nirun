/* Copyright (c) 2026 NSTDA */

import "@web_company_single_active/js/company_selector.esm";
import {beforeEach, describe, expect, test} from "@odoo/hoot";
import {
    contains,
    mountWithCleanup,
    patchWithCleanup,
    serverState,
} from "@web/../tests/web_test_helpers";
import {SwitchCompanyMenu} from "@web/webclient/switch_company_menu/switch_company_menu";
import {cookie} from "@web/core/browser/cookie";
import {user} from "@web/core/user";

describe.current.tags("desktop");

// Rows of the menu, in order
const ROWS = ["Hermit", "Herman's", "Heroes TM", "Hercules", "Hulk"];

/**
 * Mount the switcher with these active companies and open it; the active
 * companies after a switch are the "cids" cookie.
 */
async function openMenu(cids) {
    patchWithCleanup(
        user.activeCompanies,
        cids.map((cid) => serverState.companies.find((company) => company.id === cid))
    );
    await mountWithCleanup(SwitchCompanyMenu);
    await contains(".dropdown-toggle").click();
}

const logInto = (name) => contains(`.log_into:eq(${ROWS.indexOf(name)})`).click();

beforeEach(() => {
    cookie.set("cids", "3");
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
    await openMenu([3]);

    // Upstream: 1-4-5 (the branches of Heroes TM too)
    await logInto("Heroes TM");
    expect(".dropdown-menu").toHaveCount(0, {message: "dropdown is closed"});
    expect(cookie.get("cids")).toBe("1");
});

test("log into a branch: only that branch", async () => {
    await openMenu([3]);

    await logInto("Hercules");
    expect(cookie.get("cids")).toBe("4");
});

test("log into a company without branches: only that company", async () => {
    await openMenu([3]);

    await logInto("Herman's");
    expect(cookie.get("cids")).toBe("2");
});

test("several active companies: log into one keeps only it", async () => {
    await openMenu([3, 1, 4, 5]);
    expect(".fa-check-square").toHaveCount(4);

    // Upstream: 2-1-3-4-5 (the other selected companies stay active)
    await logInto("Herman's");
    expect(cookie.get("cids")).toBe("2");
});
