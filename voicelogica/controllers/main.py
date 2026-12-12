import base64
import hashlib
import secrets
from html import escape
from urllib.parse import urlencode

import requests

from odoo import _, http
from odoo.http import request

from ..models.res_config_settings import DEFAULT_API_URL, DEFAULT_APP_URL

TIMEOUT_SECONDS = 15
SESSION_KEY = "voicelogica_connect"
SETTINGS_URL = "/odoo/settings#voicelogica_setting"


class VoiceLogicaConnect(http.Controller):
    """«Connect to Voice Logica»: the admin approves in Voice Logica, which sends a one-time code back here;
    this server trades it (with its PKCE verifier, kept in the admin's session) for an API key that can only
    place calls. The key never travels through the browser."""

    @http.route("/voicelogica/connect", type="http", auth="user", methods=["GET"])
    def connect(self):
        if not request.env.user.has_group("base.group_system"):
            return self._page(_("Only an Odoo administrator can connect Voice Logica."))
        params = request.env["ir.config_parameter"].sudo()
        verifier = secrets.token_urlsafe(48)
        state = secrets.token_urlsafe(24)
        return_url = request.httprequest.host_url.rstrip("/") + "/voicelogica/connect/done"
        request.session[SESSION_KEY] = {"state": state, "verifier": verifier, "return_url": return_url}
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        query = urlencode({"app": "odoo", "return_url": return_url, "code_challenge": challenge, "state": state})
        app_url = (params.get_param("voicelogica.app_url") or DEFAULT_APP_URL).rstrip("/")
        return request.redirect(f"{app_url}/connect/app?{query}", local=False)

    @http.route("/voicelogica/connect/done", type="http", auth="user", methods=["GET"])
    def connect_done(self, code=None, state=None, error=None, **_kw):
        pending = request.session.pop(SESSION_KEY, None)
        if not request.env.user.has_group("base.group_system"):
            return self._page(_("Only an Odoo administrator can connect Voice Logica."))
        if error:
            return self._page(_("Voice Logica was not connected: the connection was cancelled."))
        if not pending or not code or not state or not secrets.compare_digest(state, pending["state"]):
            return self._page(_("This connection link has expired. Press Connect to Voice Logica again."))
        params = request.env["ir.config_parameter"].sudo()
        base_url = (params.get_param("voicelogica.api_url") or DEFAULT_API_URL).rstrip("/")
        try:
            response = requests.post(
                f"{base_url}/api/v1/app-connect/token",
                json={"code": code, "codeVerifier": pending["verifier"], "returnUrl": pending["return_url"]},
                timeout=TIMEOUT_SECONDS,
            )
            body = response.json() if response.content else {}
        except (requests.RequestException, ValueError):
            return self._page(_("Voice Logica could not be reached. Try again in a moment."))
        if not response.ok or not body.get("apiKey"):
            return self._page(body.get("reason") or _("Voice Logica did not connect. Press Connect to Voice Logica again."))
        params.set_param("voicelogica.api_key", body["apiKey"])
        params.set_param("voicelogica.company_name", body.get("companyName") or "")
        return request.redirect(SETTINGS_URL)

    def _page(self, message):
        html = (
            '<!DOCTYPE html><html><head><meta charset="utf-8"><title>Voice Logica</title></head>'
            '<body style="font-family:sans-serif;max-width:560px;margin:80px auto;text-align:center">'
            f"<p>{escape(message)}</p><p><a href=\"{SETTINGS_URL}\">{escape(_('Back to Settings'))}</a></p></body></html>"
        )
        return request.make_response(html, headers=[("Content-Type", "text/html; charset=utf-8")])
