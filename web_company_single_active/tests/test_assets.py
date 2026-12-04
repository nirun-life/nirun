#  Copyright (c) 2026 NSTDA

from odoo.tests import TransactionCase, tagged


def compile_css(env, bundle_name):
    """The CSS of a bundle, compiled now (not from the cache), and the errors."""
    qweb = env["ir.qweb"]
    files, _remains = qweb._get_asset_content(bundle_name)
    bundle = qweb._get_asset_bundle(bundle_name, files, env=env, css=True, js=False)
    css = bundle.preprocess_css()
    return css, bundle.css_errors


@tagged("-at_install", "post_install")
class TestAssets(TransactionCase):
    def test_backend_bundle(self):
        css, errors = compile_css(self.env, "web.assets_backend")
        self.assertFalse(errors)
        # the multi-company checkbox of the company switcher is hidden
        self.assertIn("toggle_company", css)
