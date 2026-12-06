/** @odoo-module */

import {FormCompiler} from "@web/views/form/form_compiler";
import {getModifier} from "@web/views/view_compiler";
import {getTag} from "@web/core/utils/xml";
import {patch} from "@web/core/utils/patch";
import {toStringExpression} from "@web/views/utils";

/**
 * Same rule as core compileNotebook: pages that are always invisible get no slot.
 * @param {Element} page
 * @param {Object} params
 * @returns {Boolean}
 */
function isCompiled(page, params) {
    const invisible = getModifier(page, "invisible");
    return params.compileInvisibleNodes || !(invisible === "True" || invisible === "1");
}

patch(FormCompiler.prototype, {
    /**
     * Adds the page attributes to the slots of core's notebook:
     * - icon: a Font Awesome class shown before the title;
     * - badge, info: a field name, its value is shown as a badge after the title
     *   (badge) or under it (info, web_notebook_collapse).
     * The notebook gets the orientation of the arch (default "horizontal").
     * @override
     */
    compileNotebook(el, params) {
        const pages = [...el.children].filter(
            (child) => getTag(child, true) === "page" && isCompiled(child, params)
        );
        const orientation = el.getAttribute("orientation") || "horizontal";
        const noteBook = super.compileNotebook(el, params);
        const slots = [...noteBook.children].filter((child) =>
            child.hasAttribute("t-set-slot")
        );
        slots.forEach((slot, index) => {
            const page = pages[index];
            if (page.getAttribute("icon")) {
                slot.setAttribute(
                    "icon",
                    toStringExpression(page.getAttribute("icon"))
                );
            }
            for (const attribute of ["badge", "info"]) {
                if (page.getAttribute(attribute)) {
                    const field = toStringExpression(page.getAttribute(attribute));
                    slot.setAttribute(
                        attribute,
                        `__comp__.props.record.data[${field}]`
                    );
                }
            }
        });
        noteBook.setAttribute("orientation", toStringExpression(orientation));
        return noteBook;
    },
});
