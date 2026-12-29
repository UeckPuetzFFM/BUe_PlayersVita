"""Configuration flow for Football Player Stats."""
from __future__ import annotations
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from .const import (DOMAIN, PLAYER_NAME, RWE_STATS_URL, DEFAULT_INTERVAL_MINUTES,
    MIN_INTERVAL_MINUTES, MAX_INTERVAL_MINUTES, DEFAULT_SOURCE_RWE,
    DEFAULT_SOURCE_DFB, DEFAULT_SOURCE_TRANSFERMARKT, DEFAULT_SOURCE_FUPA)

class FootballPlayerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 4
    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id("elias_huth_2026_27_all_matches")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=PLAYER_NAME, data={"url": RWE_STATS_URL})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return FootballPlayerOptionsFlow(config_entry)

class FootballPlayerOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self._entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            if not any(user_input.get(k, False) for k in ("source_rwe", "source_dfb", "source_transfermarkt", "source_fupa")):
                return self.async_show_form(step_id="init", data_schema=self._schema(), errors={"base": "one_source_required"})
            user_input["manual_season"] = user_input.get("manual_season", "2026/27").strip()
            user_input["manual_club"] = user_input.get("manual_club", "Sportfreunde Siegen").strip()
            if not user_input["manual_season"] or not user_input["manual_club"]:
                return self.async_show_form(step_id="init", data_schema=self._schema(), errors={"base": "manual_fields_required"})
            from datetime import datetime
            user_input["manual_updated_at"] = datetime.now().astimezone().isoformat()
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=self._schema())

    def _schema(self):
        opts = self._entry.options
        return vol.Schema({
            vol.Optional("interval", default=opts.get("interval", DEFAULT_INTERVAL_MINUTES)): vol.All(vol.Coerce(int), vol.Range(min=MIN_INTERVAL_MINUTES, max=MAX_INTERVAL_MINUTES)),
            vol.Optional("source_rwe", default=opts.get("source_rwe", DEFAULT_SOURCE_RWE)): bool,
            vol.Optional("source_dfb", default=opts.get("source_dfb", DEFAULT_SOURCE_DFB)): bool,
            vol.Optional("source_transfermarkt", default=opts.get("source_transfermarkt", DEFAULT_SOURCE_TRANSFERMARKT)): bool,
            vol.Optional("source_fupa", default=opts.get("source_fupa", DEFAULT_SOURCE_FUPA)): bool,
            vol.Optional("manual_season", default=opts.get("manual_season", "2026/27")): str,
            vol.Optional("manual_club", default=opts.get("manual_club", "Sportfreunde Siegen")): str,
            vol.Optional("manual_goals", default=opts.get("manual_goals", 0)): vol.All(vol.Coerce(int), vol.Range(min=0, max=999)),
            vol.Optional("manual_assists", default=opts.get("manual_assists", 0)): vol.All(vol.Coerce(int), vol.Range(min=0, max=999)),
            vol.Optional("elf_der_woche_total", default=opts.get("elf_der_woche_total", 23)): vol.All(vol.Coerce(int), vol.Range(min=0, max=999)),
            vol.Optional("elf_der_woche_season", default=opts.get("elf_der_woche_season", 4)): vol.All(vol.Coerce(int), vol.Range(min=0, max=999)),
        })
