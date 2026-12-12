from odoo import fields, models

DEFAULT_API_URL = "https://api.voicelogica.ai"


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    voicelogica_api_key = fields.Char(string="Voice Logica API key", config_parameter="voicelogica.api_key")

    def action_voicelogica_test(self):
        self.set_values()
        return self.env["res.users"].voicelogica_test()
