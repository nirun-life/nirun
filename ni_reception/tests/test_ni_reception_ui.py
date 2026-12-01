#  Copyright (c) 2026 NSTDA
from odoo.tests import HttpCase, tagged

WAIT_FOR = """
const deadline = Date.now() + 20000;
const check = () => {
    if (document.querySelector("SELECTOR")) {
        console.log("test successful");
    } else if (Date.now() > deadline) {
        console.error("button not found");
    } else {
        setTimeout(check, 200);
    }
};
check();
"""


@tagged("post_install", "-at_install")
class TestNiReceptionUi(HttpCase):
    def _check_button(self, view_type):
        self.browser_js(
            f"/web#action=ni_patient.ni_encounter_action&view_type={view_type}",
            WAIT_FOR.replace("SELECTOR", ".o_ni_reception_button"),
            login="admin",
        )

    def test_reception_button_on_encounter_list(self):
        self._check_button("list")

    def test_reception_button_on_encounter_kanban(self):
        self._check_button("kanban")
