/** @odoo-module **/
/* Copyright (c) 2023 NSTDA */
import {KanbanController} from "@web/views/kanban/kanban_controller";
import {ListController} from "@web/views/list/list_controller";
import {patch} from "@web/core/utils/patch";
import {useService} from "@web/core/utils/hooks";

const {onWillStart, useComponent} = owl;

/**
 * Add a "Reception" button to the encounter list and kanban for reception users.
 * The controllers are patched rather than replaced with a js_class, so other
 * modules (ni_patient_bulk) can add their own button to the same views.
 */
export function useReceptionButton() {
    const component = useComponent();
    const user = useService("user");
    const action = useService("action");
    component.showReceptionButton = false;
    onWillStart(async () => {
        component.showReceptionButton = await user.hasGroup("ni_reception.group_user");
    });
    component.onClickReception = () =>
        action.doAction("ni_reception.ni_reception_action_form");
}

patch(ListController.prototype, "ni_reception.ListController", {
    setup() {
        this._super(...arguments);
        if (this.props.resModel === "ni.encounter") {
            useReceptionButton();
        }
    },
});

patch(KanbanController.prototype, "ni_reception.KanbanController", {
    setup() {
        this._super(...arguments);
        if (this.props.resModel === "ni.encounter") {
            useReceptionButton();
        }
    },
});
