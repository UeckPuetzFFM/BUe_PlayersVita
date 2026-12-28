"""Football Player Stats integration."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN, DEFAULT_INTERVAL_MINUTES, RWE_STATS_URL
from .coordinator import FootballPlayerCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Older entries may have empty data after an earlier migration.
    rwe_url = entry.data.get("url") or RWE_STATS_URL
    interval = entry.options.get("interval", DEFAULT_INTERVAL_MINUTES)
    source_rwe = False  # RWE is no longer an independently selectable statistics source.
    source_dfb = entry.options.get("source_dfb", True)
    source_transfermarkt = entry.options.get("source_transfermarkt", True)
    source_fupa = entry.options.get("source_fupa", True)

    coordinator = FootballPlayerCoordinator(
        hass,
        rwe_url,
        timedelta(minutes=interval),
        pause_rwe=True,
        source_dfb=source_dfb,
        source_transfermarkt=source_transfermarkt,
        source_fupa=source_fupa,
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Restore missing legacy data and migrate entries to version 4."""
    data = dict(entry.data)
    if not data.get("url"):
        data["url"] = RWE_STATS_URL

    options = dict(entry.options)
    options.setdefault("interval", DEFAULT_INTERVAL_MINUTES)
    # Version 1.9.2: explicitly reactivate RWE for existing installations.
    # The user can disable it again later in the integration options.
    options["source_rwe"] = False
    options.setdefault("source_dfb", True)
    options.setdefault("source_transfermarkt", True)
    options.setdefault("source_fupa", True)
    options.setdefault("manual_season", "2026/27")
    options.setdefault("manual_club", "Sportfreunde Siegen")
    options.setdefault("manual_goals", 0)
    options.setdefault("manual_assists", 0)
    options.setdefault("elf_der_woche_total", 23)
    options.setdefault("elf_der_woche_season", 4)

    hass.config_entries.async_update_entry(
        entry, data=data, options=options, version=4
    )
    return True
