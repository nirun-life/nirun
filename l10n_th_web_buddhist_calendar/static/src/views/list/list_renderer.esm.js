/** @odoo-module **/

import {ListRenderer} from "@web/views/list/list_renderer";
import {patch} from "web.utils";
import {registry} from "@web/core/registry";
import {buddhistFormatOptions} from "../../core/l10n/buddhist_dates.esm";

const formatters = registry.category("formatters");

patch(ListRenderer.prototype, "l10n_th_web_buddhist_calendar.list_renderer", {
    getFormattedValue(column, record) {
        const fieldName = column.name;
        const field = this.fields[fieldName];
        const formatter = formatters.get(field.type, (val) => val);
        let formatOptions = {
            escape: false,
            data: record.data,
            isPassword: "password" in column.rawAttrs,
            digits: column.rawAttrs.digits
                ? JSON.parse(column.rawAttrs.digits)
                : field.digits,
            field: record.fields[fieldName],
        };
        const data = record.data[fieldName];
        if (field.type === "date" || field.type === "datetime") {
            formatOptions = buddhistFormatOptions(data, field.type, formatOptions);
        }
        return formatter(data, formatOptions);
    },
});
