from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from .ni_holder_mixin import boolean_search_value

# Fields a requester may fill in. Everything else on a request (status,
# approval, acknowledgement) is set by the workflow.
REQUESTER_FIELDS = {
    "company_id",
    "device_id",
    "dispose_type_id",
    "holder_employee_id",
    "holder_partner_id",
    "image_1920",
    "new_holder_employee_id",
    "new_holder_partner_id",
    "new_holder_type",
    "request_reason",
    "request_type",
    "state",
}


class DeviceRequest(models.Model):
    _name = "ni.device.request"
    _description = "Device Holding Change Request"
    _inherit = ["ni.identifier.mixin", "image.mixin", "ni.holder.mixin"]
    _rec_name = "identifier"

    _order = "create_date DESC"

    company_id = fields.Many2one(
        "res.company", required=True, index=True, default=lambda self: self.env.company
    )
    device_id = fields.Many2one(
        "ni.device",
        string="Device",
        required=True,
        index=True,
        check_company=True,
        ondelete="cascade",
    )
    device_image = fields.Image(related="device_id.image_1920", string="Device Image")
    device_identifier = fields.Char(
        related="device_id.identifier", string="Device Identifier"
    )

    # -------------------------
    # Request Type (Workflow)
    # -------------------------
    request_type = fields.Selection(
        [
            ("request_hold", "Request Holding"),
            ("request_return", "Return Device"),
            ("request_transfer", "Transfer Holder"),
            ("request_dispose", "Dispose Device"),
        ],
        required=True,
        string="Request Type",
    )

    request_reason = fields.Html(
        string="Request Reason",
    )

    dispose_type_id = fields.Many2one(
        "ni.device.dispose.type",
        string="Disposal Method",
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        string="Status",
        default="draft",
        index=True,
    )

    # -------------------------
    # New Holder: for request_type = request_hold || request_transfer
    # -------------------------
    new_holder_type = fields.Selection(
        [
            ("employee", "Employee"),
            ("partner", "Contact"),
        ],
        default="employee",
        string="Holder Type",
    )

    new_holder_name = fields.Char("New Holder Name", compute="_compute_new_holder_name")

    new_holder_partner_id = fields.Many2one(
        "res.partner",
        string="New Holder",
    )
    new_holder_employee_id = fields.Many2one(
        "hr.employee",
        string="New Holder (Employee)",
        check_company=True,
    )

    acknowledged = fields.Boolean(string="Acknowledged")
    acknowledged_date = fields.Datetime(
        string="Acknowledged Date",
        readonly=True,
    )

    is_transfer_to_me = fields.Boolean(
        compute="_compute_is_transfer_to_me",
        search="_search_is_transfer_to_me",
    )

    # -------------------------
    # Approval System
    # -------------------------
    approved_by = fields.Many2one(
        "res.users",
        string="By",
        readonly=True,
    )

    approve_date = fields.Datetime(
        string="Approval Date",
        readonly=True,
    )

    approval_note = fields.Html(
        string="Approval Note",
    )

    @api.onchange("new_holder_type")
    def _onchange_holder_type(self):
        for rec in self:
            if rec.new_holder_type == "partner":
                rec.new_holder_employee_id = False
                rec.new_holder_partner_id = False

    @api.onchange("new_holder_employee_id")
    def _onchange_new_holder_employee(self):
        for rec in self:
            if rec.new_holder_employee_id:
                # autofill partner จาก employee
                partner = (
                    rec.new_holder_employee_id.user_id.partner_id
                    or rec.new_holder_employee_id.address_home_id
                )
                rec.new_holder_partner_id = partner  # สำหรับ field new_holder_id

                if rec.request_type == "request_hold":
                    rec.holder_employee_id = rec.new_holder_employee_id.id
                    rec.holder_partner_id = partner

    # ---------------------------------------------------
    # Compute Fields
    # ---------------------------------------------------

    @api.depends("new_holder_employee_id", "new_holder_partner_id")
    def _compute_new_holder_name(self):
        for rec in self:
            rec.new_holder_name = (
                rec.new_holder_employee_id.name or rec.new_holder_partner_id.name or ""
            )

    @api.depends("new_holder_partner_id", "new_holder_partner_id.user_id")
    def _compute_is_transfer_to_me(self):
        user = self.env.user
        partner = user.partner_id

        for rec in self:
            rec.is_transfer_to_me = (
                rec.request_type == "request_transfer"
                and rec.new_holder_partner_id
                and (
                    rec.new_holder_partner_id.user_id == user
                    or rec.new_holder_partner_id == partner
                )
            )

    def _search_is_transfer_to_me(self, operator, value):
        user = self.env.user
        partner = user.partner_id

        domain = [
            "&",
            ("request_type", "=", "request_transfer"),
            "&",
            ("new_holder_partner_id", "!=", False),
            "|",
            ("new_holder_partner_id.user_id", "=", user.id),
            ("new_holder_partner_id", "=", partner.id),
        ]
        if boolean_search_value(operator, value):
            return domain
        return ["!"] + domain

    @api.depends("device_id", "device_id.image_1920")
    def _compute_device_image(self):
        for rec in self.with_context(bin_size=False):
            rec.device_image_1920 = rec.device_id.image_1920

    def _check_requester_access(self):
        """Check the caller's role, company and the device before any sudo."""
        user = self.env.user
        if not user.has_group("ni_patient.group_user"):
            raise AccessError(_("You are not allowed to request device changes."))
        self.device_id.check_access_rights("read")
        self.device_id.check_access_rule("read")
        companies = self.env.companies
        is_manager = user.has_group("ni_patient.group_manager")
        for rec in self:
            # read the device as the caller, so is_holder is the caller's
            device = rec.device_id.with_env(self.env)
            if rec.company_id not in companies or rec.company_id != (
                device.company_id or rec.company_id
            ):
                raise AccessError(
                    _(
                        "Request %s belongs to a company you are not working in.",
                        rec.display_name,
                    )
                )
            if rec.request_type == "request_hold":
                allowed = (
                    device.state == "available"
                    and device.availability_status == "available"
                )
                employee = user.sudo().employee_id
                own = rec.new_holder_employee_id.id == employee.id and (
                    rec.new_holder_partner_id.id
                    in (
                        False,
                        user.partner_id.id,
                        employee.address_home_id.id,
                        employee.work_contact_id.id,
                    )
                )
                allowed = allowed and (is_manager or own)
            elif rec.request_type == "request_dispose":
                allowed = (
                    device.can_request_as_holder
                    or device.not_repairable
                    or device.availability_status == "lost"
                )
            else:
                allowed = device.can_request_as_holder
            if rec.request_type != "request_hold" and (
                rec.holder_employee_id != device.holder_employee_id
                or rec.holder_partner_id != device.holder_partner_id
            ):
                allowed = False
            if not allowed:
                raise AccessError(
                    _(
                        "You cannot make this request for device %s.",
                        device.display_name,
                    )
                )

    def action_submit(self):
        self._check_requester_access()
        for rec in self:
            if rec.state != "draft":
                raise UserError(
                    _("Request %s has already been submitted.", rec.display_name)
                )
            if not (
                rec.create_uid == self.env.user
                or self.env.user.has_group("ni_patient.group_manager")
            ):
                raise AccessError(
                    _("Only the requester can submit request %s.", rec.display_name)
                )
        for rec in self.sudo():
            device = rec.device_id

            # state ของ request
            rec.state = "pending"

            if rec.request_type == "request_hold":
                # device ต้องว่างก่อน
                rec.holder_employee_id = rec.new_holder_employee_id.id
                rec.holder_partner_id = rec.new_holder_partner_id.id
                if device.state == "available":
                    device.write(
                        {
                            "state": "pending",
                        }
                    )

    def action_approve(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Approve Request"),
            "res_model": "ni.device.request",
            "res_id": self.id,  # <<< record เดิม
            "view_mode": "form",
            "view_id": self.env.ref(
                "ni_device.ni_device_request_view_form_wizard_approval"
            ).id,
            "target": "new",
            "context": {
                "approval_action": "approve",
            },
        }

    def action_reject(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Reject Request"),
            "res_model": "ni.device.request",
            "res_id": self.id,  # <<< record เดิม
            "view_mode": "form",
            "view_id": self.env.ref(
                "ni_device.ni_device_request_view_form_wizard_approval"
            ).id,
            "target": "new",
            "context": {
                "approval_action": "reject",
            },
        }

    def action_confirm_approval(self):
        for rec in self:
            action = rec.env.context.get("approval_action")

            if action == "approve":
                rec._action_approve_confirm()
            elif action == "reject":
                rec._action_reject_confirm()

    def _action_approve_confirm(self):
        for rec in self:
            rec.state = "approved"
            rec.approve_date = fields.Datetime.now()
            rec.approved_by = self.env.user.id
            device = rec.device_id
            approve_date = rec.approve_date

            # หา holder ปัจจุบันในประวัติ (ที่ยังไม่ถูกปิด)
            last_history = self.env["ni.device.holder"].search(
                [("device_id", "=", device.id), ("end_date", "=", False)],
                limit=1,
                order="start_date desc",
            )

            # =============================================
            # 1) HOLD → สร้างประวัติใหม่ (start_date)
            # =============================================
            if rec.request_type == "request_hold":
                # ปิดประวัติเก่า (ถ้ามี)
                if last_history:
                    last_history.end_date = approve_date

                # สร้างประวัติใหม่
                self.env["ni.device.holder"].create(
                    {
                        "device_id": device.id,
                        "holder_employee_id": rec.holder_employee_id.id
                        if rec.holder_employee_id
                        else False,
                        "holder_partner_id": rec.holder_partner_id.id
                        if rec.holder_partner_id
                        else False,
                        "start_date": approve_date,
                        "request_id": rec.id,
                    }
                )

                # อัปเดต device
                device.holder_employee_id = rec.holder_employee_id
                device.holder_partner_id = rec.holder_partner_id
                device.state = "in_use"

            # ==================================================
            # 2) RETURN หรือ DISPOSE → ปิดประวัติเดิม (end_date)
            # ==================================================
            elif rec.request_type in ["request_return", "request_dispose"]:
                if last_history:
                    last_history.end_date = approve_date

                if rec.request_type in ["request_dispose"]:
                    device.disposed_date = approve_date
                    device.availability_status = "disposed"

                # อัปเดต device
                device.holder_employee_id = False
                device.holder_partner_id = False
                device.state = (
                    "available" if rec.request_type == "request_return" else "disposed"
                )

            # ==================================================
            # 3) TRANSFER → ปิดเดิม + สร้างใหม่
            # ==================================================
            elif rec.request_type == "request_transfer":

                # ปิดประวัติเก่าของ holder เดิม
                if last_history:
                    last_history.end_date = approve_date

                # สร้างประวัติใหม่ของ holder ใหม่
                self.env["ni.device.holder"].create(
                    {
                        "device_id": device.id,
                        "holder_employee_id": rec.new_holder_employee_id.id
                        if rec.new_holder_employee_id
                        else False,
                        "holder_partner_id": rec.new_holder_partner_id.id
                        if rec.new_holder_partner_id
                        else False,
                        "start_date": approve_date,
                        "request_id": rec.id,
                    }
                )

                # อัปเดต device
                device.holder_employee_id = rec.new_holder_employee_id
                device.holder_partner_id = rec.new_holder_partner_id
                device.state = "in_use"

    def _action_reject_confirm(self):
        for rec in self:
            rec.state = "rejected"
            rec.approve_date = fields.Datetime.now()
            rec.approved_by = self.env.user.id
            device = rec.device_id

            if rec.request_type == "request_hold":
                device.state = "available"

    def action_acknowledged(self):
        self.check_access_rights("read")
        self.check_access_rule("read")
        for rec in self:
            if (
                rec.request_type != "request_transfer"
                or rec.state not in ("pending", "approved")
                or rec.company_id not in self.env.companies
                or not rec.is_transfer_to_me
            ):
                raise AccessError(
                    _(
                        "Only the new holder can acknowledge request %s.",
                        rec.display_name,
                    )
                )
        for rec in self.sudo():
            rec.acknowledged = True
            rec.acknowledged_date = fields.Datetime.now()

    @api.model_create_multi
    def create(self, vals_list):
        if self.check_access_rights("create", raise_exception=False):
            return super().create(vals_list)
        # A requester has no create right: check what they send, create with
        # sudo, then check the new requests before the transaction ends.
        for vals in vals_list:
            extra = set(vals) - REQUESTER_FIELDS
            if extra:
                raise AccessError(
                    _(
                        "You cannot set these fields on a request: %s",
                        ", ".join(sorted(extra)),
                    )
                )
            if vals.get("state", "draft") != "draft":
                raise AccessError(_("A new request must be a draft."))
        context = {
            key: value
            for key, value in self.env.context.items()
            if not key.startswith("default_")
            or (key[8:] in REQUESTER_FIELDS and key != "default_state")
        }
        records = (
            super(DeviceRequest, self.with_env(self.env(context=context, su=True)))
            .create(vals_list)
            .with_env(self.env)
        )
        if records.sudo().filtered(
            lambda r: r.state != "draft"
            or r.approved_by
            or r.approve_date
            or r.acknowledged
        ):
            raise AccessError(_("A new request must be a draft."))
        records._check_requester_access()
        return records
