from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, common, new_test_user
from odoo.tools.safe_eval import safe_eval


class TestDeviceAccess(common.TransactionCase):
    """Repair and request actions check the caller before they use sudo."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.other_company = cls.env["res.company"].create({"name": "Other Hospital"})
        companies = [(6, 0, (cls.company | cls.other_company).ids)]

        def user(login, group):
            return new_test_user(
                cls.env,
                login=login,
                groups=f"base.group_user,{group}",
                company_id=cls.company.id,
                company_ids=companies,
            )

        cls.viewer = user("ni_device_viewer", "ni_patient.group_viewer")
        cls.holder = user("ni_device_holder", "ni_patient.group_user")
        cls.stranger = user("ni_device_stranger", "ni_patient.group_user")
        cls.manager = user("ni_device_manager", "ni_patient.group_manager")
        cls.holder_employee = cls.env["hr.employee"].create(
            {"name": "Holder", "user_id": cls.holder.id}
        )
        cls.stranger_employee = cls.env["hr.employee"].create(
            {"name": "Stranger", "user_id": cls.stranger.id}
        )

        cls.definition = cls.env["ni.device.definition"].create(
            {"name": "Infusion Pump", "model_number": "IP-1"}
        )
        cls.device = cls._device("SN-ACCESS-1", cls.company)
        cls.other_device = cls._device("SN-ACCESS-2", cls.other_company)
        cls.free_device = cls._device("SN-ACCESS-3", cls.company, held=False)

    @classmethod
    def _device(cls, serial, company, held=True):
        vals = {
            "name": serial,
            "definition_id": cls.definition.id,
            "serial_number": serial,
            "received_date": fields.Date.today(),
            "company_id": company.id,
            "state": "available",
        }
        if held:
            vals.update(
                {
                    "holder_employee_id": cls.holder_employee.id,
                    "holder_partner_id": cls.holder.partner_id.id,
                    "state": "in_use",
                }
            )
        return cls.env["ni.device"].create(vals)

    def _repair(self, device=None):
        device = device or self.device
        return self.env["ni.device.repair"].create(
            {"device_id": device.id, "company_id": device.company_id.id}
        )

    def _request_vals(self, device=None, request_type="request_return"):
        device = device or self.device
        return {
            "device_id": device.id,
            "company_id": device.company_id.id,
            "request_type": request_type,
            "holder_employee_id": device.holder_employee_id.id,
            "holder_partner_id": device.holder_partner_id.id,
        }

    # ------------------------------------------------------------------
    # Repair
    # ------------------------------------------------------------------

    def test_repair_read_only_user_cannot_submit(self):
        repair = self._repair()
        with self.assertRaises(AccessError):
            repair.with_user(self.viewer).action_submit()
        self.assertEqual(repair.state, "draft")
        self.assertEqual(self.device.availability_status, "available")

    def test_repair_other_user_cannot_submit(self):
        repair = self._repair()
        with self.assertRaises(AccessError):
            repair.with_user(self.stranger).action_submit()
        self.assertEqual(repair.state, "draft")

    def test_repair_read_only_user_cannot_confirm(self):
        repair = self._repair()
        repair.action_submit()
        confirm = repair.with_user(self.viewer).with_context(
            state_action="repair_result"
        )
        with self.assertRaises(AccessError):
            confirm.action_confirm()
        self.assertEqual(repair.state, "damaged")
        self.assertEqual(self.device.availability_status, "damaged")

    def test_repair_holder_runs_the_workflow(self):
        repair = self._repair().with_user(self.holder)
        repair.action_submit()
        self.assertEqual(repair.state, "damaged")
        self.assertEqual(self.device.availability_status, "damaged")
        repair.with_context(state_action="repairing").action_confirm()
        self.assertEqual(repair.state, "repairing")
        repair.with_context(state_action="repair_result").action_confirm()
        self.assertEqual(repair.state, "completed")
        self.assertEqual(self.device.availability_status, "available")

    def test_repair_manager_can_confirm(self):
        repair = self._repair()
        repair.action_submit()
        repair.with_user(self.manager).with_context(
            state_action="repair_result"
        ).action_confirm()
        self.assertEqual(repair.state, "completed")

    def test_repair_state_transitions(self):
        repair = self._repair().with_user(self.holder)
        with self.assertRaises(UserError):
            repair.with_context(state_action="repairing").action_confirm()
        with self.assertRaises(UserError):
            repair.with_context(state_action="unknown").action_confirm()
        repair.action_submit()
        with self.assertRaises(UserError):
            repair.action_submit()

    def test_repair_device_outside_active_companies(self):
        repair = self._repair(self.other_device)
        holder = repair.with_user(self.holder).with_context(
            allowed_company_ids=self.company.ids
        )
        with self.assertRaises(AccessError):
            holder.action_submit()
        self.assertEqual(repair.state, "draft")
        self.assertEqual(self.other_device.availability_status, "available")

    # ------------------------------------------------------------------
    # Request
    # ------------------------------------------------------------------

    def test_request_read_only_user_cannot_create(self):
        requests = self.env["ni.device.request"].with_user(self.viewer)
        with self.assertRaises(AccessError):
            requests.create(self._request_vals())

    def test_request_holder_creates_and_submits(self):
        requests = self.env["ni.device.request"].with_user(self.holder)
        request = requests.create(self._request_vals())
        self.assertEqual(request.state, "draft")
        request.action_submit()
        self.assertEqual(request.state, "pending")

    def test_request_other_user_cannot_create(self):
        requests = self.env["ni.device.request"].with_user(self.stranger)
        with self.assertRaises(AccessError):
            requests.create(self._request_vals())

    def test_request_holder_cannot_set_workflow_fields(self):
        requests = self.env["ni.device.request"].with_user(self.holder)
        for vals in (
            {"state": "approved"},
            {"approved_by": self.manager.id},
            {"acknowledged": True},
        ):
            with self.assertRaises(AccessError):
                requests.create(dict(self._request_vals(), **vals))

    def test_request_context_defaults_are_ignored(self):
        requests = self.env["ni.device.request"].with_user(self.holder)
        request = requests.with_context(
            default_state="approved", default_approved_by=self.manager.id
        ).create(self._request_vals())
        self.assertEqual(request.state, "draft")
        self.assertFalse(request.approved_by)

    def test_request_hold_only_for_yourself(self):
        requests = self.env["ni.device.request"].with_user(self.holder)
        vals = {
            "device_id": self.free_device.id,
            "company_id": self.company.id,
            "request_type": "request_hold",
            "new_holder_employee_id": self.stranger_employee.id,
            "new_holder_partner_id": self.stranger.partner_id.id,
        }
        with self.assertRaises(AccessError):
            requests.create(dict(vals))
        vals.update(
            {
                "new_holder_employee_id": self.holder_employee.id,
                "new_holder_partner_id": self.holder.partner_id.id,
            }
        )
        request = requests.create(vals)
        request.action_submit()
        self.assertEqual(request.state, "pending")
        self.assertEqual(self.free_device.state, "pending")

    def test_request_device_outside_active_companies(self):
        requests = (
            self.env["ni.device.request"]
            .with_user(self.holder)
            .with_context(allowed_company_ids=self.company.ids)
        )
        with self.assertRaises(AccessError):
            requests.create(self._request_vals(self.other_device))

    def test_request_only_requester_submits(self):
        request = (
            self.env["ni.device.request"]
            .with_user(self.holder)
            .create(self._request_vals())
        )
        with self.assertRaises(AccessError):
            request.with_user(self.stranger).action_submit()
        self.assertEqual(request.state, "draft")

    def test_return_form_for_a_contact_holder(self):
        """A holder with a contact but no employee returns through the form."""
        contact_user = new_test_user(
            self.env,
            login="ni_device_contact_holder",
            groups="base.group_user,ni_patient.group_user",
            company_id=self.company.id,
        )
        device = self.env["ni.device"].create(
            {
                "name": "SN-ACCESS-4",
                "definition_id": self.definition.id,
                "serial_number": "SN-ACCESS-4",
                "received_date": fields.Date.today(),
                "company_id": self.company.id,
                "holder_partner_id": contact_user.partner_id.id,
                "state": "in_use",
            }
        )
        action = device.with_user(contact_user).action_request_return()
        self.assertEqual(
            action["context"]["default_holder_partner_id"], contact_user.partner_id.id
        )
        requests = (
            self.env["ni.device.request"]
            .with_user(contact_user)
            .with_context(**action["context"])
        )
        request = Form(requests, view=action["views"][0][0]).save()
        request.action_submit()
        self.assertEqual(request.state, "pending")

    # ------------------------------------------------------------------
    # Report lost / found
    # ------------------------------------------------------------------

    def _report(self, user, device, action_type):
        wizard = (
            self.env["ni.device.report.lost.wizard"]
            .with_user(user)
            .with_context(allowed_company_ids=self.company.ids)
            .create({"device_id": device.id, "action_type": action_type})
        )
        return wizard.action_confirm()

    def test_report_lost_and_found_in_the_same_company(self):
        self._report(self.holder, self.device, "lost")
        self.assertEqual(self.device.availability_status, "lost")
        # any patient user of the company may report it found
        self._report(self.stranger, self.device, "found")
        self.assertEqual(self.device.availability_status, "available")

    def test_report_lost_needs_the_holder_or_a_manager(self):
        for user in (self.viewer, self.stranger):
            with self.assertRaises(AccessError):
                self._report(user, self.device, "lost")
        self.assertEqual(self.device.availability_status, "available")
        self._report(self.manager, self.device, "lost")
        self.assertEqual(self.device.availability_status, "lost")

    def test_report_read_only_user_cannot_report_found(self):
        self.device.availability_status = "lost"
        with self.assertRaises(AccessError):
            self._report(self.viewer, self.device, "found")
        self.assertEqual(self.device.availability_status, "lost")

    def test_report_device_outside_active_companies(self):
        with self.assertRaises(AccessError):
            self._report(self.holder, self.other_device, "lost")
        self.assertEqual(self.other_device.availability_status, "available")
        self.other_device.availability_status = "lost"
        with self.assertRaises(AccessError):
            self._report(self.stranger, self.other_device, "found")
        self.assertEqual(self.other_device.availability_status, "lost")
        reports = self.other_device.message_ids.filtered(
            lambda m: "reported as LOST" in m.body or "Device found" in m.body
        )
        self.assertFalse(reports)

    def test_report_state(self):
        with self.assertRaises(UserError):
            self._report(self.holder, self.device, "found")
        self._report(self.holder, self.device, "lost")
        with self.assertRaises(UserError):
            self._report(self.holder, self.device, "lost")

    # ------------------------------------------------------------------
    # Boolean searches
    # ------------------------------------------------------------------

    def _search_ids(self, model, domain, user):
        return self.env[model].with_user(user).search(domain).ids

    def test_search_is_holder(self):
        model = "ni.device"
        for domain in (
            [("is_holder", "=", True)],
            [("is_holder", "!=", False)],
            [("is_holder", "in", [True])],
            [("is_holder", "not in", [False])],
        ):
            found = self._search_ids(model, domain, self.holder)
            self.assertIn(self.device.id, found, domain)
            self.assertNotIn(self.free_device.id, found, domain)
        for domain in (
            [("is_holder", "=", False)],
            [("is_holder", "!=", True)],
            [("is_holder", "not in", [True])],
            [("is_holder", "in", [False])],
        ):
            found = self._search_ids(model, domain, self.holder)
            self.assertNotIn(self.device.id, found, domain)
            self.assertIn(self.free_device.id, found, domain)

    def test_search_is_transfer_to_me(self):
        model = "ni.device.request"
        transfer = self.env[model].create(
            dict(
                self._request_vals(request_type="request_transfer"),
                new_holder_employee_id=self.stranger_employee.id,
                new_holder_partner_id=self.stranger.partner_id.id,
            )
        )
        other = self.env[model].create(self._request_vals())
        for domain in (
            [("is_transfer_to_me", "=", True)],
            [("is_transfer_to_me", "in", [True])],
            [("is_transfer_to_me", "not in", [False])],
        ):
            found = self._search_ids(model, domain, self.stranger)
            self.assertIn(transfer.id, found, domain)
            self.assertNotIn(other.id, found, domain)
        for domain in (
            [("is_transfer_to_me", "=", False)],
            [("is_transfer_to_me", "!=", True)],
            [("is_transfer_to_me", "not in", [True])],
        ):
            found = self._search_ids(model, domain, self.stranger)
            self.assertNotIn(transfer.id, found, domain)
            self.assertIn(other.id, found, domain)

    def test_my_holding_request_action(self):
        action = self.env.ref("ni_device.ni_device_request_my_action")
        domain = safe_eval(action.domain)
        model = "ni.device.request"
        held = self.env[model].create(self._request_vals())
        transfer = self.env[model].create(
            dict(
                self._request_vals(request_type="request_transfer"),
                new_holder_employee_id=self.stranger_employee.id,
                new_holder_partner_id=self.stranger.partner_id.id,
            )
        )
        found = self._search_ids(model, domain, self.holder)
        self.assertIn(held.id, found)
        found = self._search_ids(model, domain, self.stranger)
        self.assertIn(transfer.id, found)
        self.assertNotIn(held.id, found)
        found = self._search_ids(model, domain, self.viewer)
        self.assertFalse(set(found) & {held.id, transfer.id})
