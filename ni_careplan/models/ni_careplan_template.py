#  Copyright (c) 2025 NSTDA
from odoo import api, fields, models


class CareplanTemplate(models.Model):
    _name = "ni.careplan.template"
    _description = "Careplan Template"
    _inherit = "ni.coding"

    def _default_company_id(self):
        if self.env.user.has_group("ni_patient.group_admin"):
            return False
        return self.env.company.id

    company_id = fields.Many2one(
        "res.company",
        required=False,
        index=True,
        default=lambda self: self._default_company_id(),
    )
    shared_category_ids = fields.Many2many(
        related="company_id.careplan_category_ids",
    )
    category_id = fields.Many2one(
        "ni.careplan.category",
        required=False,
        index=True,
        domain="['|', ('company_id', '=', company_id), "
        "'&', ('company_id', '=', False), ('id', 'in', shared_category_ids)]",
    )
    condition_code_ids = fields.Many2many(
        "ni.condition.code",
        "ni_careplan_template_condition_code",
        "template_id",
        "code_id",
    )

    goal_category_id = fields.Many2one(related="category_id.goal_category_id")
    goal_code_ids = fields.Many2many(
        "ni.goal.code", "ni_careplan_template_goal_code", "template_id", "code_id"
    )
    observation_type_ids = fields.Many2many(
        "ni.observation.type",
        "ni_careplan_template_observation_type_rel",
        "template_id",
        "type_id",
        string="Observation Types",
    )
    service_category_id = fields.Many2one(related="category_id.service_category_id")
    service_request_ids = fields.One2many(
        "ni.careplan.template.service.request", "template_id"
    )
    medication_request_ids = fields.One2many(
        "ni.careplan.template.medication.request", "template_id"
    )


class ServiceRequestTemplate(models.Model):
    _name = "ni.careplan.template.service.request"
    _description = "Care Plan Template Service Request"

    company_id = fields.Many2one(related="template_id.company_id", copy=False)
    template_id = fields.Many2one("ni.careplan.template", copy=False)
    name = fields.Char("Service Name", required=True)
    category_id = fields.Many2one(
        "ni.service.category",
        domain=lambda self: [
            ("id", "!=", self.env.ref("ni_service.categ_routine").id),
        ],
    )
    timing_tmpl_id = fields.Many2one("ni.timing.template")
    service_ids = fields.Many2many(
        "ni.service",
        "ni_careplan_template_service_request_code",
        "request_id",
        "code_id",
        check_company=True,
    )

    service_domain = fields.Char(compute="_compute_service_domain")

    @api.depends("category_id")
    def _compute_service_domain(self):
        routine = self.env.ref("ni_service.categ_routine")
        for rec in self:
            if rec.category_id:
                domain = [("category_id", "=", rec.category_id.id)]
            else:
                domain = [("category_id", "!=", routine.id)]
            rec.service_domain = str(domain)

    @api.onchange("service_ids")
    def _onchange_service_ids(self):
        for rec in self:
            if rec.service_ids:
                name = ", ".join(rec.service_ids.mapped("name"))
                rec.name = name[:128] if len(name) > 128 else name

    def copy_data(self, default=None):
        # if not "timing_id" in default and not self.timing_id:
        # default["timing_id"] = self.timing_tmpl_id.id
        return super().copy_data(default)


class MedicationRequestTemplate(models.Model):
    _name = "ni.careplan.template.medication.request"
    _description = "Careplan Template Medication Request"
    _inherit = "ni.medication.abstract"

    company_id = fields.Many2one(
        related="template_id.company_id", copy=False, store=True
    )
    template_id = fields.Many2one(
        "ni.careplan.template", required=True, copy=False, ondelete="cascade"
    )
    quantity = fields.Float("Qty", default=1.0, required=True)
    note = fields.Char()

    def copy_data(self, default=None):
        vals_list = super().copy_data(default)
        # each copy (a care plan medication from the wizard, or a copied line)
        # gets its own schedule: the template keeps its timing and time-of-day rows
        for rec, vals in zip(self, vals_list, strict=True):
            vals.pop("timing_id", None)
            if rec.timing_id:
                vals["timing_id"] = rec._copy_timing().id
        return vals_list

    def _copy_timing(self):
        """Copy the whole schedule, with its own time-of-day rows."""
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
