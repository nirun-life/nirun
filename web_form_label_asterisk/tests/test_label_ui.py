#  Copyright (c) 2026 NSTDA

from odoo.tests import HttpCase, tagged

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

ARCH = """
<xpath expr="//field[@name='vat']" position="after">
    <field name="ref" string="Asterisk Ref" required="1" />
    <field name="barcode" string="Asterisk Optional" />
</xpath>
"""


@tagged("post_install", "-at_install")
class TestLabelUi(HttpCase):
    def test_asterisk_on_required_label_only(self):
        self.env["ir.ui.view"].create(
            {
                "name": "web_form_label_asterisk test fields",
                "model": "res.partner",
                "inherit_id": self.env.ref("base.view_partner_form").id,
                "arch": ARCH,
            }
        )
        partner = self.env["res.partner"].create({"name": "Asterisk Partner"})
        check = """() => {
            const label = (text) =>
                [...document.querySelectorAll(".o_form_label")].find((el) =>
                    el.innerText.includes(text)
                );
            const shown = (el) =>
                Boolean(el) && getComputedStyle(el).display !== "none";
            const required = label("Asterisk Ref");
            const optional = label("Asterisk Optional");
            return Boolean(required && optional)
                && required.classList.contains("o_form_label_required")
                && shown(required.querySelector(".o_form_label_asterisk"))
                && !shown(optional.querySelector(".o_form_label_asterisk"));
        }"""
        self.browser_js(
            f"/web#id={partner.id}&model=res.partner&view_type=form",
            WAIT_FOR.replace("CHECK", check),
            login="admin",
        )
