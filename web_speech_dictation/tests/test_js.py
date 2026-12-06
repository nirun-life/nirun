#  Copyright (c) 2026 NSTDA

from odoo.tests import HttpCase, tagged

from odoo.addons.web.tests.test_js import unit_test_error_checker


@tagged("post_install", "-at_install")
class TestDictationJs(HttpCase):
    def test_dictation_controller(self):
        # runs static/tests/dictation_controller.test.js in the browser (Hoot)
        self.browser_js(
            "/web/tests?headless&loglevel=2&timeout=15000&filter=web_speech_dictation",
            "",
            "",
            login="admin",
            timeout=600,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=unit_test_error_checker,
        )
