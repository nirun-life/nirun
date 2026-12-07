#  Copyright (c) 2023 NSTDA

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import unit_test_error_checker


@tagged("post_install", "-at_install")
class TestBuddhistCalendarJs(HttpCase):
    def test_unit_tests(self):
        # runs static/tests/buddhist_calendar.test.js in the browser (Hoot)
        self.browser_js(
            "/web/tests?headless&loglevel=2&timeout=15000&filter=l10n_th_web_buddhist_calendar",
            "",
            "",
            login="admin",
            timeout=600,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=unit_test_error_checker,
        )
