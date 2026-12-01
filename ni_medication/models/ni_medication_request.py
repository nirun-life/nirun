#  Copyright (c) 2024 NSTDA

from odoo import api, fields, models


class MedicationRequest(models.Model):
    _name = "ni.medication.request"
    _description = "Medication Request"
    _inherit = [
        "ni.workflow.request.mixin",
        "ni.medication.abstract",
        "ni.identifier.mixin",
    ]

    reason_ids = fields.Many2many(related="encounter_id.reason_ids")
    reason_id = fields.Many2one(
        "ni.encounter.reason", "Indication", domain="[('id', 'in', reason_ids)]"
    )

    quantity = fields.Float(required=True)
    quantity_display = fields.Char(
        compute="_compute_quantity_display", store=True, readonly=False
    )
    days_supply = fields.Integer()
    note = fields.Text()
    color = fields.Integer(related="dosage_id.color")
    medication_dispense_ids = fields.One2many(
        "ni.medication.dispense", "medication_request_id"
    )
    medication_dispense_count = fields.Integer(
        compute="_compute_medication_dispense_count"
    )

    @api.depends("medication_dispense_ids")
    def _compute_medication_dispense_count(self):
        for rec in self:
            rec.medication_dispense_count = len(rec.medication_dispense_ids)

    @api.depends("quantity", "medication_dose_unit_id")
    def _compute_quantity_display(self):
        for rec in self:
            quantity = (
                int(rec.quantity)
                if rec.quantity.is_integer()
                else round(rec.quantity, 2)
            )
            if rec.medication_dose_unit_id:
                rec.quantity_display = "{} {}".format(
                    quantity, rec.medication_dose_unit_id.name
                )
            else:
                rec.quantity_display = str(quantity)

    def action_dispense(self):
        self.ensure_one()
        ctx = dict(self.env.context)
        request = self.copy_data()[0]

        ctx.update({"isCopy": True})

        ctx.update(
            {
                "default_{}".format(k): v
                for k, v in request.items()
                if k in self.env["ni.medication.dispense"]._fields
            }
        )
        ctx.update(
            {
                "default_medication_request_id": self.id,
                "default_request_id": self.request_id.id,
            }
        )
        view = {
            "name": "Dispense",
            "res_model": "ni.medication.dispense",
            "type": "ir.actions.act_window",
            "target": self.env.context.get("target", "new"),
            "view_type": "form",
            "views": [[False, "form"]],
            "context": ctx,
        }
        return view

    @api.onchange("quantity", "medication_dose_unit_id")
    def _onchange_quantity_display(self):
        for rec in self:
            rec._compute_quantity_display()

    def action_active_request(self):
        for rec in self:
            rec.state = "active"

    def action_onhold_request(self):
        for rec in self:
            rec.state = "on-hold"

    def action_revoke_request(self):
        for rec in self:
            rec.state = "revoked"

    def copy_data(self, default=None):
        vals_list = super().copy_data(default)
        # the copy gets its own timing and time-of-day rows, never the ones of
        # the request: editing a dispense must not change the prescription
        for rec, vals in zip(self, vals_list):
            vals.pop("timing_id", None)
            if rec.timing_id:
                vals["timing_id"] = rec._copy_timing().id
        return vals_list

    def _copy_timing(self):
        """Copy the whole schedule: repeat type, days of week, events, frequency,
        period, the since/until window and the time-of-day rows."""
        self.ensure_one()
        timing = self.timing_id
        return timing.copy(
            {
                "bound_start": timing.bound_start,
                "bound_end": timing.bound_end,
                "time_of_day": [
                    fields.Command.create(tod.copy_data({"timing_id": False})[0])
                    for tod in timing.time_of_day
                ],
            }
        )
