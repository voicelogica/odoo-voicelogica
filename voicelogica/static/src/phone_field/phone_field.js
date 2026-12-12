import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { PhoneField } from "@web/views/fields/phone/phone_field";

/** "Call" next to every phone number: places the call through Voice Logica, the way the user's profile says. */
export class VoiceLogicaCallButton extends Component {
    static template = "voicelogica.CallButton";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.title = _t("Call with Voice Logica");
    }

    get number() {
        return this.props.record.data[this.props.name];
    }

    async onClick() {
        const { record } = this.props;
        try {
            const message = await this.orm.call("res.users", "voicelogica_click_to_call", [
                this.number,
                record.resModel,
                record.resId || false,
            ]);
            this.notification.add(message, { type: "success" });
        } catch (error) {
            // Caught here, so Odoo shows no error dialog: show the server's reason (no key, phone not registered, ...).
            const message = error?.data?.message || _t("The call could not be started.");
            this.notification.add(message, { type: "danger" });
        }
    }
}

patch(PhoneField, {
    components: { ...PhoneField.components, VoiceLogicaCallButton },
});
