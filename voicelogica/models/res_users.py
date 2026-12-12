import requests

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .res_config_settings import DEFAULT_API_URL

TIMEOUT_SECONDS = 15


class ResUsers(models.Model):
    _inherit = "res.users"

    voicelogica_email = fields.Char(
        string="Voice Logica email",
        help="The email you sign in to Voice Logica with. Leave empty when it is the same as your Odoo email.",
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ["voicelogica_email"]

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + ["voicelogica_email"]

    @api.model
    def _voicelogica_request(self, method, path, payload=None):
        params = self.env["ir.config_parameter"].sudo()
        key = params.get_param("voicelogica.api_key")
        if not key:
            raise UserError(_("Voice Logica is not connected yet. An administrator presses Connect to Voice Logica in Settings."))
        base_url = params.get_param("voicelogica.api_url") or DEFAULT_API_URL
        try:
            response = requests.request(
                method,
                f"{base_url.rstrip('/')}/api/v1{path}",
                json=payload,
                headers={"x-api-key": key},
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException:
            raise UserError(_("Voice Logica could not be reached. Try again in a moment.")) from None
        try:
            body = response.json()
        except ValueError:
            body = {}
        if not response.ok:
            reason = isinstance(body, dict) and (body.get("reason") or body.get("error"))
            if response.status_code in (401, 403) and not reason:
                reason = _("Voice Logica did not accept the API key.")
            raise UserError(reason or _("Voice Logica answered with error %s.", response.status_code))
        return body

    @api.model
    def voicelogica_test(self):
        """Settings «Test connection»: which Voice Logica company the key belongs to (GET /app-connect/me)."""
        company = self._voicelogica_request("GET", "/app-connect/me").get("companyName") or ""
        self.env["ir.config_parameter"].sudo().set_param("voicelogica.company_name", company)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": _("Connected to Voice Logica company %s.", company),
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    @api.model
    def voicelogica_click_to_call(self, number, res_model=False, res_id=False):
        """Called by the phone field's Voice Logica button. Places the call for the current user, the way
        their Voice Logica profile says: their phones (or Chrome extension) ring first, or an AI assistant calls and puts them through."""
        email = self.env.user.voicelogica_email or self.env.user.email or self.env.user.login
        payload = {"destinationNumber": number, "userEmail": (email or "").strip().lower()}
        if res_model and res_id:
            record = self.env[res_model].browse(int(res_id)).exists()
            if record:
                record.check_access("read")
                payload["contactName"] = (record.display_name or "")[:120]
        result = self._voicelogica_request("POST", "/phones/calls/click-to-call", payload)
        method = result.get("method")
        if method == "ring_me":
            return _("Your phone is ringing. Pick up to be connected to %s.", number)
        if method == "browser":
            return _("Your desk phone or the Voice Logica Chrome extension is ringing. Answer to be connected to %s.", number)
        return _("Your Voice Logica assistant is calling %s and will put them through to you.", number)
