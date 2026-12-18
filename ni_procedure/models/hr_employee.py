#  Copyright (c) 2026 NSTDA

from odoo import _, api, models
from odoo.exceptions import UserError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    @api.ondelete(at_uninstall=False)
    def _unlink_except_procedure_performer(self):
        references = [f"hr.employee,{employee_id}" for employee_id in self.ids]
        if (
            self.env["ni.procedure"]
            .sudo()
            .with_context(active_test=False)
            .search_count([("performer_ref", "in", references)], limit=1)
        ):
            raise UserError(
                _(
                    "Archive employees who have performed procedures instead of deleting them."
                )
            )
