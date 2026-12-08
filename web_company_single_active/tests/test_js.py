#  Copyright (c) 2026 NSTDA

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import unit_test_error_checker


@tagged("post_install", "-at_install")
class TestCompanySelectorJs(HttpCase):
    def test_company_selector(self):
        # runs static/tests/company_selector.test.js in the browser (Hoot)
        self.browser_js(
            "/web/tests?headless&loglevel=2&timeout=15000&filter=web_company_single_active",
            "",
            "",
            login="admin",
            timeout=600,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=unit_test_error_checker,
        )
