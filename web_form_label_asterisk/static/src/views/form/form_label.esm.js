/** @odoo-module */

import {FormLabel} from "@web/views/form/form_label";
import {fieldVisualFeedback} from "@web/views/fields/field";
import {patch} from "@web/core/utils/patch";

patch(FormLabel.prototype, {
    get className() {
        const className = super.className;
        const {required} = fieldVisualFeedback(
            this.props.fieldInfo.field,
            this.props.record,
            this.props.fieldName,
            this.props.fieldInfo
        );
        return required ? `${className} o_form_label_required`.trim() : className;
    },
});
