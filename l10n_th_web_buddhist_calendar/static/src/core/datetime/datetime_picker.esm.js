/** @odoo-module **/

import {buddhistCalendar, toBuddhistYears} from "../l10n/buddhist_calendar.esm";
import {DateTimePicker} from "@web/core/datetime/datetime_picker";
import {patch} from "@web/core/utils/patch";

/*
 * The picker prints years with `DateTime#year`, not with a user format: show
 * them in B.E. in the titles and in the year and decade views. Only labels
 * change; the items keep their C.E. ranges, so a picked year is C.E.
 */
patch(DateTimePicker.prototype, {
    onWillRender() {
        super.onWillRender(...arguments);
        if (!buddhistCalendar.active) {
            return;
        }
        this.title = Array.isArray(this.title)
            ? this.title.map(toBuddhistYears)
            : toBuddhistYears(this.title);
        if (["years", "decades"].includes(this.state.precision)) {
            this.items = this.items.map((item) => ({
                ...item,
                label: toBuddhistYears(item.label),
            }));
        }
    },
});
