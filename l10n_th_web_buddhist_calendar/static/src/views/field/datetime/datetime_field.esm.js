/** @odoo-module **/

import {formatDateTime} from "@web/core/l10n/dates";
import {DateTimeField} from "@web/views/fields/datetime/datetime_field";
import {patch} from "web.utils";
import {buddhistFormatOptions} from "../../../core/l10n/buddhist_dates.esm";

patch(DateTimeField.prototype, "l10n_th_web_buddhist_calendar.datetime_field", {
    get formattedValue() {
        /** This method will only be called when field state is Read-Only . otherwise this have no affect **/
        const date = this.props.value;
        return formatDateTime(date, buddhistFormatOptions(date, "datetime"));
    },
});
