#  Copyright (c) 2026 NSTDA

from odoo.tests import tagged

from odoo.addons.web_notebook_advance.tests.common import NotebookFormCase


@tagged("post_install", "-at_install")
class TestCollapseUi(NotebookFormCase):
    def test_pages_as_accordion(self):
        # every visible page is an open accordion item, the info text is in the header
        self.check_form(
            self.partner,
            """() => {
                const find = (sel) =>
                    document.querySelectorAll(".o_notebook_collapse " + sel);
                const items = find(".o_notebook_item");
                const info = find(".o_notebook_header_info")[0];
                return items.length >= 5
                    && find(".collapse.show").length === items.length
                    && Boolean(info && info.innerText.includes("Info text"));
            }""",
        )

    def test_collapse_and_expand(self):
        self.check_form(
            self.partner,
            """() => {
                const control = (id) =>
                    document.querySelector(".o_notebook_collapse_control " + id);
                const find = (sel) =>
                    document.querySelectorAll(".o_notebook_collapse " + sel);
                const collapse = control("#btnCollapse");
                const expand = control("#btnExpand");
                if (!collapse || !expand) {
                    return false;
                }
                collapse.click();
                if (find(".collapse.show").length !== 0) {
                    throw new Error("pages still open after Collapse");
                }
                expand.click();
                const items = find(".o_notebook_item").length;
                return find(".collapse.show").length === items;
            }""",
        )
