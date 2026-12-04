#  Copyright (c) 2026 NSTDA

from lxml import etree

from odoo.tests import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestSignIn(TransactionCase):
    def test_sign_in_item_is_hidden(self):
        view = self.env.ref("portal.placeholder_user_sign_in")
        arch = view._get_combined_arch()
        if isinstance(arch, (str, bytes)):
            arch = etree.fromstring(arch)
        items = arch.xpath("//li[a[contains(@t-attf-href, '/web/login')]]")
        self.assertTrue(items)
        for item in items:
            self.assertIn("invisible", item.get("t-attf-class").split())
