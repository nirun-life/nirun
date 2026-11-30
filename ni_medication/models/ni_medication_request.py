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
        # copy the timing of each request onto its own values; the copy gets
        # its own timing and time-of-day rows, never the ones of the request
        for rec, vals in zip(self, vals_list):
            vals.pop("timing_id", None)
            if not rec.timing_id:
                continue
            vals.update(
                {
                    "timing_frequency": rec.timing_frequency,
                    "timing_frequency_max": rec.timing_frequency_max,
                    "timing_duration": rec.timing_duration,
                    "timing_duration_max": rec.timing_duration_max,
                    "timing_duration_unit": rec.timing_duration_unit,
                    "timing_period": rec.timing_period,
                    "timing_period_max": rec.timing_period_max,
                    "timing_period_unit": rec.timing_period_unit,
                    "timing_offset": rec.timing_offset,
                    "timing_tmpl_id": rec.timing_tmpl_id.id,
                    "timing_when": [fields.Command.set(rec.timing_when.ids)],
                    "timing_dow": [fields.Command.set(rec.timing_dow.ids)],
                    "timing_tod": [
                        fields.Command.create(tod.copy_data({"timing_id": False})[0])
                        for tod in rec.timing_tod
                    ],
                }
            )
        return vals_list
