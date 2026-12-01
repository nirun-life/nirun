# Part of Odoo. See LICENSE file for full copyright and licensing details.
import pytz

from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal


class AppointmentPortal(CustomerPortal):
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "appointment_count" in counters:
            values["appointment_count"] = (
                request.env["ni.appointment"].search_count(
                    [("partner_ids", "=", request.env.user.partner_id.id)]
                )
                if request.env["ni.appointment"].has_access("read")
                else 0
            )
        return values

    def _prepare_searchbar_sortings(self):
        return {
            "date": {"label": request.env._("Newest"), "order": "start desc"},
            "name": {"label": request.env._("Name"), "order": "name"},
            "performer": {
                "label": request.env._("Performer"),
                "order": "performer_id, start desc",
            },
            "company": {
                "label": request.env._("Company"),
                "order": "company_id, start desc",
            },
        }

    @http.route(["/my/appointment"], type="http", auth="user", website=True)
    def portal_my_appointments(
        self, page=1, date_begin=None, date_end=None, sortby=None, **kw
    ):
        values = self._prepare_portal_layout_values()
        Appointment = request.env["ni.appointment"]
        domain = [("partner_ids", "=", request.env.user.partner_id.id)]

        searchbar_sortings = self._prepare_searchbar_sortings()
        if not sortby:
            sortby = "date"
        order = searchbar_sortings[sortby]["order"]

        if date_begin and date_end:
            domain += [
                ("create_date", ">", date_begin),
                ("create_date", "<=", date_end),
            ]

        # search with the user's rights, render with sudo (performer, patient)
        appointments = Appointment.search(
            domain, order=order, limit=self._items_per_page
        ).sudo()

        values.update(
            {
                "appointments": appointments,
                "page_name": "appointment",
                "default_url": "/my/appointment",
                "searchbar_sortings": searchbar_sortings,
                "sortby": sortby,
            }
        )

        return request.render("ni_appointment.portal_my_appointments", values)

    @http.route(
        ["/my/appointment/<int:appointment_id>"], type="http", auth="user", website=True
    )
    def portal_my_appointment(self, appointment_id=None, **kw):
        try:
            appointment = self._document_check_access("ni.appointment", appointment_id)
        except (AccessError, MissingError):
            return request.redirect("/my")
        values = self._prepare_portal_layout_values()
        reason = request.env["ni.appointment.cancel.reason"].sudo().search([])
        values.update(
            {
                "appointment": appointment,
                "page_name": "appointment",
                "default_url": "/my/appointment",
                "reason": reason,
                "user": request.env.user,
                "tz": pytz.timezone(request.env.user.tz or "UTC"),
            }
        )
        history = "my_appointment_history"
        values = self._get_page_view_values(
            appointment, None, values, history, False, **kw
        )
        return request.render("ni_appointment.portal_my_appointment", values)

    @http.route(
        "/appointment/cancel",
        type="http",
        auth="user",
        methods=["POST"],
        website=True,
        sitemap=False,
    )
    def appointment_submit(self, **post):
        if not post or post.get("captcha"):
            return request.redirect("/my/appointment")

        try:
            appointment_id = int(post.get("appointment_id"))
            appoint = self._document_check_access("ni.appointment", appointment_id)
        except (AccessError, MissingError, TypeError, ValueError):
            return request.redirect("/my/appointment")
        reason = (
            request.env["ni.appointment.cancel.reason"]
            .sudo()
            .browse(int(post.get("reason_id") or 0))
            .exists()
        )
        if not reason or appoint.state not in ("draft", "active"):
            return request.redirect(f"/my/appointment/{appointment_id}")
        reason_id = reason.id
        reason_detail = (post.get("reason_detail") or "").strip()
        appoint.write(
            {
                "cancel_reason_id": reason_id,
                "cancel_note": reason_detail,
                "state": "revoked",
            }
        )

        return request.redirect(f"/my/appointment/{appointment_id}")
