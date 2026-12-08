#  Copyright (c) 2026 NSTDA

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import qunit_error_checker


@tagged("post_install", "-at_install")
class TestCompanySelectorJs(HttpCase):
    def test_company_selector(self):
        # runs static/tests/company_selector_tests.esm.js in the browser
        self.browser_js(
            "/web/tests?module=web_company_single_active",
            "",
            "",
            login="admin",
            timeout=600,
            error_checker=qunit_error_checker,
        )
