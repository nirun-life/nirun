#  Copyright (c) 2022 Piruin P.

from odoo import models, tools
from odoo.tools import SQL


class EncounterObservationLatest(models.Model):
    _name = "ni.encounter.observation"
    _description = "Encounter Latest Observation"
    _auto = False
    _inherit = ["ni.observation.report"]
    _order = "type_id, id"

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            SQL(
                "CREATE OR REPLACE VIEW %s AS "
                "(SELECT o.* FROM ni_observation o WHERE o.is_latest_encounter)",
                SQL.identifier(self._table),
            )
        )
