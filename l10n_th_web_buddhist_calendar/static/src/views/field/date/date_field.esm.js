/** @odoo-module **/

import {formatDate, formatDateTime} from "@web/core/l10n/dates";
import {DateField} from "@web/views/fields/date/date_field";
import {localization} from "@web/core/l10n/localization";
import {patch} from "web.utils";
import {buddhistFormatOptions} from "../../../core/l10n/buddhist_dates.esm";

patch(DateField.prototype, "l10n_th_web_buddhist_calendar.date_field", {
    get formattedValue() {
        /** This method will only be called when field state is Read-Only . otherwise this have no affect **/
        const date = this.props.value;
        return this.isDateTime
            ? formatDateTime(
                  date,
                  buddhistFormatOptions(date, "datetime", {
                      format: localization.dateFormat,
                  })
              )
            : formatDate(date, buddhistFormatOptions(date, "date"));
    },
});
