from odoo import _, fields, models
from odoo.exceptions import AccessError, UserError


class DeviceRepairHistory(models.Model):
    _name = "ni.device.repair"
    _description = "Device Repair History"
    _rec_name = "identifier"
    _inherit = ["ni.identifier.mixin", "image.mixin"]

    company_id = fields.Many2one(
        "res.company", required=True, index=True, default=lambda self: self.env.company
    )
    device_id = fields.Many2one(
        "ni.device",
        string="Device",
        required=True,
        check_company=True,
        ondelete="cascade",
    )
    device_holder_emp_id = fields.Many2one(related="device_id.holder_employee_id")
    device_holder_partner_id = fields.Many2one(related="device_id.holder_partner_id")
    device_holder_name = fields.Char(related="device_id.holder_name")
    is_holder = fields.Boolean(related="device_id.is_holder")
    is_manager = fields.Boolean(related="device_id.is_manager")

    # Date the device was damaged (Requirement)
    damage_date = fields.Datetime(
        string="Damage Date",
        required=True,
        default=fields.Datetime.now,
    )

    # Currency (Required for Monetary Fields)
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id.id,
    )

    # Repair Cost
    repair_cost = fields.Monetary(
        string="Repair Cost",
        currency_field="currency_id",
    )

    # Repair Duration (Requirement)
    repair_duration = fields.Integer(
        string="Repair Duration (days)",
    )

    # Estimated Repair Duration (optional)
    estimated_duration = fields.Integer(
        string="Estimated Duration (days)",
    )

    estimated_note = fields.Html(
        string="Estimated Note",
    )

    estimated_attachment_ids = fields.Many2many(
        "ir.attachment",
        "ni_device_repair_est_attachment_rel",
        auto_join=True,
        ondelete="cascade",
        string="Estimated Attachments",
    )

    # Estimated Repair Cost (optional)
    estimated_cost = fields.Monetary(
        string="Estimated Repair Cost",
        currency_field="currency_id",
    )

    # Additional Details
    note = fields.Html(
        string="Note",
    )

    # Additional Details
    repairing_note = fields.Html(
        string="Repairing Note",
    )

    repair_attachment_ids = fields.Many2many(
        "ir.attachment",
        "ni_device_repair_repair_attachment_rel",
        auto_join=True,
        ondelete="cascade",
        string="Attachments",
    )

    repair_technician_id = fields.Many2one(
        "res.partner",
        string="Repair Technician",
        domain=[("is_company", "=", False)],
    )

    # Repair Process Status
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("damaged", "Damaged"),
            ("repairing", "Repairing"),
            ("completed", "Completed"),
            ("not_repairable", "Not Repairable"),
        ],
        default="draft",
        string="Status",
    )

    repair_result = fields.Selection(
        [
            ("repaired", "Ready for Use"),
            ("repaired_limited", "Repaired with Limitations"),
            ("not_repairable", "Not Repairable"),
        ],
        default="repaired",
        string="Repair Result",
    )

    # Optional: Technician in charge
    technician_id = fields.Many2one(
        "res.partner",
        string="Technician",
        domain=[("is_company", "=", False)],
    )

    can_action_as_holder = fields.Boolean(
        compute="_compute_can_action_as_holder",
        store=False,
    )

    def _compute_can_action_as_holder(self):
        for rec in self:
            rec.can_action_as_holder = rec.is_holder or rec.is_manager

    def _check_repair_access(self, from_states):
        """Check that the caller may move these repairs, before any sudo.

        The caller must be a patient user who holds the device or a manager,
        the repair and its device must be in the active companies, and each
        repair must be in one of ``from_states``.
        """
        if not self.env.user.has_group("ni_patient.group_user"):
            raise AccessError(_("You are not allowed to change device repairs."))
        self.check_access_rights("read")
        self.check_access_rule("read")
        self.device_id.check_access_rights("read")
        self.device_id.check_access_rule("read")
        companies = self.env.companies
        for rec in self:
            if rec.company_id not in companies or (
                rec.device_id.company_id and rec.device_id.company_id not in companies
            ):
                raise AccessError(
                    _(
                        "Repair %s belongs to a company you are not working in.",
                        rec.display_name,
                    )
                )
            if not (rec.device_id.is_holder or rec.device_id.is_manager):
                raise AccessError(
                    _(
                        "Only the device holder or a manager can change repair %s.",
                        rec.display_name,
                    )
                )
            if rec.state not in from_states:
                raise UserError(
                    _(
                        "Repair %s cannot do this in its current status.",
                        rec.display_name,
                    )
                )

    def action_submit(self):
        self._check_repair_access(("draft",))
        for rec in self.sudo():
            rec.state = "damaged"
            rec.device_id.availability_status = "damaged"

    def action_repair_result(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Repair Result"),  # <<< ยืนยันผลการซ่อม
            "res_model": "ni.device.repair",
            "res_id": self.id,  # <<< record เดิม
            "view_mode": "form",
            "view_id": self.env.ref(
                "ni_device.ni_device_repair_view_form_wizard_confirm"
            ).id,
            "target": "new",
            "context": {
                "state_action": "repair_result",
            },
        }

    def action_begin_repair(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Begin Repair"),  # <<< ดำเนินการซ่อม
            "res_model": "ni.device.repair",
            "res_id": self.id,  # <<< record เดิม
            "view_mode": "form",
            "view_id": self.env.ref(
                "ni_device.ni_device_repair_view_form_wizard_begin_repair"
            ).id,
            "target": "new",
            "context": {
                "state_action": "repairing",
            },
        }

    def action_confirm(self):
        state_action = self.env.context.get("state_action")
        if state_action == "repairing":
            self._check_repair_access(("damaged",))
        elif state_action == "repair_result":
            self._check_repair_access(("damaged", "repairing"))
        else:
            raise UserError(_("Unknown repair step."))
        for rec in self.sudo():
            # -----------------------
            # 1) ดำเนินการซ่อม
            # -----------------------
            if state_action == "repairing":
                rec.state = "repairing"

            # -----------------------
            # 2) ยืนยันผลการซ่อม
            # -----------------------
            elif state_action == "repair_result":
                if rec.repair_result == "not_repairable":
                    rec.state = "not_repairable"
                    rec.device_id.availability_status = "damaged"
                else:
                    rec.state = "completed"
                    rec.device_id.availability_status = "available"
