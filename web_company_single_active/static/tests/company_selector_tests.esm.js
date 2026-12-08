/** @odoo-module **/
/* global QUnit */
/* Copyright (c) 2026 NSTDA */

import "@web_company_single_active/js/company_selector.esm";
import {click, getFixture, mount, patchWithCleanup} from "@web/../tests/helpers/utils";
import {SwitchCompanyMenu} from "@web/webclient/switch_company_menu/switch_company_menu";
import {browser} from "@web/core/browser/browser";
import {companyService} from "@web/webclient/company_service";
import {hotkeyService} from "@web/core/hotkeys/hotkey_service";
import {makeTestEnv} from "@web/../tests/helpers/mock_env";
import {registry} from "@web/core/registry";
import {session} from "@web/session";
import {uiService} from "@web/core/ui/ui_service";

const serviceRegistry = registry.category("services");

let target = null;

/**
 * Mount the switcher; the active companies after a switch are the cids of the
 * URL pushed by the company service.
 *
 * @param {Object} assert the QUnit assert of the test
 * @returns {Object} the company service
 */
async function mountMenu(assert) {
    const pushState = browser.history.pushState;
    patchWithCleanup(browser, {
        history: Object.assign({}, browser.history, {
            pushState(state, title, url) {
                pushState(...arguments);
                const cids = new URLSearchParams(url.split("#")[1]).get("cids");
                assert.step(cids);
            },
        }),
    });
    const env = await makeTestEnv();
    await mount(SwitchCompanyMenu, target, {env});
    await click(target.querySelector(".dropdown-toggle"));
    return env.services.company;
}

function logInto(name) {
    const item = [...target.querySelectorAll(".log_into")].find(
        (el) => el.textContent.trim() === name
    );
    return click(item);
}

QUnit.module("CompanySelector", (hooks) => {
    hooks.beforeEach(() => {
        /**
         *   Hermit
         *   Herman's
         *   Heroes TM
         *      Hercules
         *      Hulk
         */
        patchWithCleanup(session.user_companies, {
            allowed_companies: {
                3: {
                    id: 3,
                    name: "Hermit",
                    sequence: 1,
                    parent_id: false,
                    child_ids: [],
                },
                2: {
                    id: 2,
                    name: "Herman's",
                    sequence: 2,
                    parent_id: false,
                    child_ids: [],
                },
                1: {
                    id: 1,
                    name: "Heroes TM",
                    sequence: 3,
                    parent_id: false,
                    child_ids: [4, 5],
                },
                4: {id: 4, name: "Hercules", sequence: 4, parent_id: 1, child_ids: []},
                5: {id: 5, name: "Hulk", sequence: 5, parent_id: 1, child_ids: []},
            },
            disallowed_ancestor_companies: {},
            current_company: 3,
        });
        serviceRegistry.add("ui", uiService);
        serviceRegistry.add("company", companyService);
        serviceRegistry.add("hotkey", hotkeyService);
        target = getFixture();
    });

    QUnit.test(
        "log into a company with branches: only that company",
        async (assert) => {
            const company = await mountMenu(assert);
            assert.deepEqual(company.activeCompanyIds, [3]);

            // Upstream: 1-4-5 (the branches of Heroes TM too)
            await logInto("Heroes TM");
            assert.containsNone(target, ".dropdown-menu", "dropdown is closed");
            assert.verifySteps(["1"]);
        }
    );

    QUnit.test("log into a branch: only that branch", async (assert) => {
        await mountMenu(assert);

        await logInto("Hercules");
        assert.verifySteps(["4"]);
    });

    QUnit.test(
        "log into a company without branches: only that company",
        async (assert) => {
            await mountMenu(assert);

            await logInto("Herman's");
            assert.verifySteps(["2"]);
        }
    );

    QUnit.test(
        "several active companies: log into one keeps only it",
        async (assert) => {
            Object.assign(browser.location, {hash: "cids=3-1-4-5"});
            const company = await mountMenu(assert);
            assert.deepEqual(company.activeCompanyIds, [3, 1, 4, 5]);

            // Upstream: 2-3-1-4-5 (the other selected companies stay active)
            await logInto("Herman's");
            assert.verifySteps(["2"]);
        }
    );
});
