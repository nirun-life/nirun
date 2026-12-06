#  Copyright (c) 2026 NSTDA

from odoo.tests import tagged

from .common import NotebookFormCase


@tagged("post_install", "-at_install")
class TestNotebookUi(NotebookFormCase):
    def test_page_icon_and_badge(self):
        # the header of the badge page shows the icon and the field value
        self.check_form(
            self.partner,
            """() => {
                const icon = document.querySelector(".o_notebook i.fa.fa-flask");
                const header = icon && icon.parentElement;
                const badge = header && header.querySelector(".badge.text-bg-primary");
                return Boolean(badge && badge.innerText.trim() === "7");
            }""",
        )

    def test_no_badge_without_value(self):
        self.partner.color = 0
        self.check_form(
            self.partner,
            """() => {
                const icon = document.querySelector(".o_notebook i.fa.fa-flask");
                return Boolean(icon && !icon.parentElement.querySelector(".badge"));
            }""",
        )
