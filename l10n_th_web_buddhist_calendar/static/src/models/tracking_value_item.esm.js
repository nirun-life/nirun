/** @odoo-module **/

import {isBuddhistLang, toBuddhistYears} from "../core/l10n/buddhist_dates.esm";
import {registerPatch} from "@mail/model/model_core";

registerPatch({
    name: "TrackingValueItem",
    fields: {
        formattedValue: {
            /**
             * The server sends tracked dates in C.E.: format them as usual,
             * then show the year in B.E. (the date itself is never shifted).
             *
             * @override
             */
            compute() {
                const value = this._super();
                if (this.value && ["date", "datetime"].includes(this.fieldType) && isBuddhistLang()) {
                    return toBuddhistYears(value);
                }
                return value;
            },
        },
    },
});
