/** @odoo-module */

import {Notebook} from "@web/core/notebook/notebook";
import {patch} from "@web/core/utils/patch";
import {onMounted} from "@odoo/owl";

function masonryLayout() {
    var $grid = document.querySelector(".o_notebook_collapse.row");
    if ($grid !== null) {
        /* eslint no-undef: 0 */
        var masonry = new Masonry($grid, {
            percentPosition: true,
        });
        masonry.layout();
    }
}

function AddListener() {
    var elems = document.querySelectorAll(".o_notebook_collapse.row .collapse");
    [].forEach.call(elems, function (el) {
        el.addEventListener("shown.bs.collapse", masonryLayout, false);
        el.addEventListener("hidden.bs.collapse", masonryLayout, false);
    });
    return elems;
}

patch(Notebook.prototype, {
    setup() {
        super.setup();
        onMounted(() => AddListener());
    },
    collapXpand(collapseState) {
        var elems = document.querySelectorAll(".o_notebook_collapse .collapse");
        var btns = document.querySelectorAll(
            ".accordion-button.o_notebook_header_button"
        );
        if (collapseState) {
            [].forEach.call(elems, function (el) {
                el.classList.remove("show");
            });
            [].forEach.call(btns, function (btn) {
                btn.classList.add("collapsed");
            });
        } else {
            [].forEach.call(elems, function (el) {
                el.classList.add("show");
            });
            [].forEach.call(btns, function (btn) {
                btn.classList.remove("collapsed");
            });
        }
        masonryLayout();
    },
});
