from odoo import fields, models

DEFAULT_API_URL = "https://api.voicelogica.ai"
DEFAULT_APP_URL = "https://app.voicelogica.ai"


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    voicelogica_api_key = fields.Char(string="Voice Logica API key", config_parameter="voicelogica.api_key")
    voicelogica_company_name = fields.Char(string="Voice Logica company", config_parameter="voicelogica.company_name", readonly=True)

    def action_voicelogica_connect(self):
        return {"type": "ir.actions.act_url", "url": "/voicelogica/connect", "target": "self"}

    def action_voicelogica_disconnect(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("voicelogica.api_key", False)
        params.set_param("voicelogica.company_name", False)
        return {"type": "ir.actions.client", "tag": "reload"}

    def action_voicelogica_test(self):
        self.set_values()
        return self.env["res.users"].voicelogica_test()
