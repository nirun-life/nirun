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
    def test_web_font_in_bundle(self):
        css, errors = compile_css(self.env, "web.assets_backend")
        self.assertFalse(errors)
        self.assertIn("NotoSans-Regular-latin.woff2", css)
        self.assertIn("NotoSansThai-Regular-thai.woff2", css)
        css, errors = compile_css(self.env, "web.assets_frontend")
        self.assertFalse(errors)
        self.assertIn("NotoSans-Regular-latin.woff2", css)

    def test_report_font_in_bundle(self):
        css, errors = compile_css(self.env, "web.report_assets_common")
        self.assertFalse(errors)
        self.assertIn("NotoSansThai-Regular.ttf", css)
        self.assertIn("NotoSerifThai-Regular.ttf", css)

    def test_company_font(self):
        fonts = dict(self.env["res.company"]._fields["font"].selection)
        self.assertIn("NotoSans", fonts)
        self.assertIn("NotoSerif", fonts)
        self.env.company.font = "NotoSans"
        self.assertEqual(self.env.company.font, "NotoSans")
