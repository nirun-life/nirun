#  Copyright (c) 2023 NSTDA

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import qunit_error_checker


@tagged("post_install", "-at_install")
class TestBuddhistCalendarJs(HttpCase):
    def test_qunit(self):
        # runs static/tests/buddhist_calendar_tests.esm.js in the browser
        self.browser_js(
            "/web/tests?module=l10n_th_web_buddhist_calendar",
            "",
            "",
            login="admin",
            timeout=600,
            error_checker=qunit_error_checker,
        )
