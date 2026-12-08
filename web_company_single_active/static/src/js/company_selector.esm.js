/** @odoo-module **/
/* Copyright (c) 2026 NSTDA */

import {CompanySelector} from "@web/webclient/switch_company_menu/switch_company_menu";
import {patch} from "@web/core/utils/patch";

// Logging into a company from the switcher makes it the only active company.
// Upstream "loginto" also activates every branch of the company (and keeps
// the other selected ones in multi-company mode): skip both while it runs.
patch(CompanySelector.prototype, {
    switchCompany(mode, companyId) {
        if (mode !== "loginto") {
            return super.switchCompany(mode, companyId);
        }
        this._singleActiveLogin = true;
        try {
            return super.switchCompany(mode, companyId);
        } finally {
            this._singleActiveLogin = false;
        }
    },
    _isSingleCompanyMode() {
        return this._singleActiveLogin || super._isSingleCompanyMode();
    },
    _getBranches(companyId) {
        return this._singleActiveLogin ? [] : super._getBranches(companyId);
    },
});
