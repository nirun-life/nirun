import {Interaction} from "@web/public/interaction";
import {registry} from "@web/core/registry";

/**
 * Booking form: once a practitioner, a date and a time are chosen, show how
 * many appointments the practitioner already has in that half hour.
 */
export class AppointmentSlotCount extends Interaction {
    static selector = ".o_ni_appointment_form";

    dynamicContent = {
        "#appointment_practitioner_id, #appointment_start, #appointment_start_time": {
            "t-on-change": this.onChange,
        },
        "#dvNoOfApp": {
            "t-att-class": () => ({"d-none": this.count === null}),
        },
        "#NoOfApp": {
            "t-out": () => (this.count === null ? "" : String(this.count)),
        },
    };

    setup() {
        this.count = null;
    }

    async onChange() {
        this.count = null;
        const value = (selector) => this.el.querySelector(selector)?.value;
        const params = {
            performer_id: value("#appointment_practitioner_id"),
            start_date: value("#appointment_start"),
            start_time: value("#appointment_start_time"),
        };
        if (Object.values(params).some((v) => !v)) {
            return;
        }
        const response = await this.waitFor(
            fetch(`/appointment/check?${new URLSearchParams(params)}`)
        );
        if (response.ok) {
            const data = await this.waitFor(response.json());
            this.count = data.count;
        }
    }
}

registry
    .category("public.interactions")
    .add("ni_appointment_website.appointment_slot_count", AppointmentSlotCount);
