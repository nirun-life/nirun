#  Copyright (c) 2026 NSTDA

from datetime import datetime

from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("-at_install", "post_install")
class TestGoalObservationAccess(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_2 = cls.env["res.company"].create({"name": "Other clinic"})
        partner = cls.env["res.partner"].create({"name": "Observed Patient"})
        cls.patient = cls.env["ni.patient"].create({"partner_id": partner.id})
        cls.obs_type = cls.env["ni.observation.type"].create(
            {"name": "Goal weight", "code": "GOAL-WEIGHT", "value_type": "float"}
        )
        Observation = cls.env["ni.observation"]
        cls.own = Observation.create(
            {
                "patient_id": cls.patient.id,
                "type_id": cls.obs_type.id,
                "value_float": 70.0,
                "occurrence": datetime(2026, 1, 1),
            }
        )
        cls.other = Observation.create(
            {
                "patient_id": cls.patient.id,
                "type_id": cls.obs_type.id,
                "value_float": 60.0,
                "occurrence": datetime(2026, 2, 1),
            }
        )
        # as if read by another clinic sharing the patient (company comes from the
        # patient on create)
        cls.other.flush_recordset()
        cls.env.cr.execute(
            "UPDATE ni_observation SET company_id = %s WHERE id = %s",
            [cls.company_2.id, cls.other.id],
        )
        cls.other.invalidate_recordset(["company_id"])
        cls.goal = cls.env["ni.goal"].create(
            {
                "name": "Weight",
                "patient_id": cls.patient.id,
                "state_id": cls.env.ref("ni_goal.goal_state_proposed").id,
                "observation_type_id": cls.obs_type.id,
            }
        )

    def _user(self, groups):
        return new_test_user(
            self.env,
            login=f"obs.{groups}",
            groups=groups,
            company_id=self.env.company.id,
            company_ids=[(6, 0, self.env.company.ids)],
        )

    def test_superuser_sees_the_latest(self):
        self.assertEqual(self.other.company_id, self.company_2)
        self.assertEqual(self.goal.observation_id, self.other)

    def test_record_rules_apply(self):
        """A user of the first company does not get the other company's reading."""
        user = self._user("ni_patient.group_user,ni_observation.group_viewer")
        goal = self.goal.with_user(user)
        self.assertEqual(goal.observation_id, self.own)
        self.assertEqual(goal.observation_ids, self.own)

    def test_without_observation_rights(self):
        """No observation at all, and the goal can still change state."""
        user = self._user("ni_patient.group_user")
        self.assertFalse(user.has_group("ni_observation.group_viewer"))
        goal = self.goal.with_user(user)
        self.assertFalse(goal.observation_id)
        self.assertFalse(goal.observation_ids)
        goal.write({"state_id": self.env.ref("ni_goal.goal_state_active").id})
        self.assertEqual(self.goal.state_id.code, "active")
