#  Copyright (c) 2026 NSTDA

from odoo.tests import HttpCase

# Polls until the check returns true, then reports success; any error fails the test.
WAIT_FOR = """
const deadline = Date.now() + 20000;
const check = () => {
    let ok = false;
    try {
        ok = (CHECK)();
    } catch (error) {
        console.error(error);
        return;
    }
    if (ok) {
        console.log("test successful");
    } else if (Date.now() > deadline) {
        const form = document.querySelector(".o_form_view");
        console.error("check failed: " + (form ? form.innerText.slice(0, 300) : ""));
    } else {
        setTimeout(check, 200);
    }
};
check();
"""

# Five pages: one with an icon and a badge, one with info text.
TEST_ARCH = """
<xpath expr="//sheet/notebook" position="inside">
    <page string="Badge Page" name="test_badge_page" icon="fa-flask" badge="color">
        <field name="color" />
    </page>
    <page string="Info Page" name="test_info_page" info="ref">
        <field name="ref" />
    </page>
</xpath>
"""


class NotebookFormCase(HttpCase):
    """Opens a partner form whose notebook uses the page attributes."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["ir.ui.view"].create(
            {
                "name": "web_notebook_advance test pages",
                "model": "res.partner",
                "inherit_id": cls.env.ref("base.view_partner_form").id,
                "arch": TEST_ARCH,
            }
        )
        cls.partner = cls.env["res.partner"].create(
            {"name": "Notebook Partner", "color": 7, "ref": "Info text"}
        )

    def form_url(self, record):
        return f"/web#id={record.id}&model={record._name}&view_type=form"

    def check_form(self, record, check):
        self.browser_js(
            self.form_url(record),
            WAIT_FOR.replace("CHECK", check),
            login="admin",
        )
