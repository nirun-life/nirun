#  Copyright (c) 2026 NSTDA

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import qunit_error_checker


@tagged("post_install", "-at_install")
class TestDictationJs(HttpCase):
    def test_dictation_controller(self):
        # runs static/tests/dictation_controller_tests.js in the browser
        self.browser_js(
            "/web/tests?module=web_speech_dictation",
            "",
            "",
            login="admin",
            timeout=600,
            error_checker=qunit_error_checker,
        )
