#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


def compile_css(env, bundle_name):
    """The CSS of a bundle, compiled now (not from the cache), and the errors."""
    qweb = env["ir.qweb"]
    bundle = qweb._get_asset_bundle(bundle_name, css=True, js=False)
    css = bundle.preprocess_css()
    return css, bundle.css_errors


@tagged("-at_install", "post_install")
class TestAssets(TransactionCase):
    def test_font_in_bundle(self):
        css, errors = compile_css(self.env, "web.assets_backend")
        self.assertFalse(errors)
        self.assertIn("Kanit-Regular.ttf", css)

    def test_font_in_website_bundle(self):
        css, errors = compile_css(self.env, "web.assets_frontend")
        self.assertFalse(errors)
        self.assertIn("Kanit-Regular.ttf", css)
