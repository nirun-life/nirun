/** @odoo-module **/
/* Copyright (c) 2024 NSTDA */
import {KanbanController} from "@web/views/kanban/kanban_controller";
import {ListController} from "@web/views/list/list_controller";
import {patch} from "@web/core/utils/patch";
import {useService} from "@web/core/utils/hooks";

const {onWillStart, useComponent} = owl;

/**
 * Add a bulk encounter button to the encounter list and kanban for users who
 * can create encounters. The controllers are patched rather than replaced with
 * a js_class, so other modules (ni_reception) can add their own button too.
 */
export function useBulkButton() {
    const component = useComponent();
    const user = useService("user");
    const action = useService("action");
    component.showBulkButton = false;
    onWillStart(async () => {
        component.showBulkButton = await user.hasGroup("ni_patient.group_user");
    });
    component.onClickBulk = () =>
        action.doAction("ni_patient_bulk.ni_encounter_bulk_action");
}

patch(ListController.prototype, "ni_patient_bulk.ListController", {
    setup() {
        this._super(...arguments);
        if (this.props.resModel === "ni.encounter") {
            useBulkButton();
        }
    },
});

patch(KanbanController.prototype, "ni_patient_bulk.KanbanController", {
    setup() {
        this._super(...arguments);
        if (this.props.resModel === "ni.encounter") {
            useBulkButton();
        }
    },
});
