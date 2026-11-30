from markupsafe import Markup

from odoo import fields, models
from odoo.exceptions import AccessError, UserError


class DeviceReportLostWizard(models.TransientModel):
    _name = "ni.device.report.lost.wizard"
    _description = "Report Device Lost"

    device_id = fields.Many2one(
        "ni.device",
        required=True,
        readonly=True,
    )
    note = fields.Text()

    action_type = fields.Selection(
        [
            ("lost", "Report Lost"),
            ("found", "Report Found"),
        ],
        required=True,
        readonly=True,
    )

    def _check_report_access(self):
        """Check the caller may report the device lost or found, before any sudo.

        The caller must be a patient user who can read the device, in one of the
        active companies. Reporting a device lost needs its holder or a manager;
        any patient user may report a lost device found.
        """
        device = self.device_id
        if not self.env.user.has_group("ni_patient.group_user"):
            raise AccessError(
                self.env._("You are not allowed to report a device lost or found.")
            )
        device.check_access("read")
        if device.company_id and device.company_id not in self.env.companies:
            raise AccessError(
                self.env._(
                    "Device %s belongs to a company you are not working in.",
                    device.display_name,
                )
            )
        if self.action_type == "lost":
            if not (device.is_holder or device.is_manager):
                raise AccessError(
                    self.env._(
                        "Only the device holder or a manager can report %s lost.",
                        device.display_name,
                    )
                )
            if device.state == "disposed" or device.availability_status in (
                "lost",
                "disposed",
            ):
                raise UserError(
                    self.env._(
                        "Device %s cannot be reported lost.", device.display_name
                    )
                )
        elif device.availability_status != "lost":
            raise UserError(self.env._("Device %s is not lost.", device.display_name))

    def action_confirm(self):
        self.ensure_one()
        self._check_report_access()
        device = self.device_id.sudo()
        today = fields.Date.context_today(self)

        if self.action_type == "lost":
            device.write(
                {
                    "availability_status": "lost",
                    "lost_date": today,
                }
            )
            body = Markup("<b>‼️ %s</b>") % self.env._("Device reported as LOST")
        else:
            device.write(
                {
                    "availability_status": "available",
                    "lost_date": False,
                }
            )

            body = Markup("<b>✅ %s</b>") % self.env._(
                "Device found and returned to available"
            )

        if self.note:
            body += Markup("<br/><i>%s</i><br/>%s") % (self.env._("Note:"), self.note)

        device.message_post(
            body=body,
            message_type="comment",
            subtype_xmlid="mail.mt_note",
        )

        return {"type": "ir.actions.act_window_close"}
