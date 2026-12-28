"""Sensors for Football Player Stats."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

SENSORS = {
    "goals": ("Tore – alle Spiele", "mdi:soccer", None),
    "assists": ("Assists – alle Spiele", "mdi:shoe-cleat", None),
    "scorer_points_minimum": ("Scorerpunkte – alle Spiele", "mdi:chart-line", None),
    "appearances": ("Einsätze – alle Spiele", "mdi:calendar-check", None),
    "minutes": ("Spielminuten – alle Spiele", "mdi:clock-outline", UnitOfTime.MINUTES),
    "yellow_cards": ("Gelbe Karten – alle Spiele", "mdi:card", None),
    "red_cards": ("Rote Karten – alle Spiele", "mdi:card", None),
    "yellow_red_cards": ("Gelb-Rote Karten – alle Spiele", "mdi:card-account-details", None),
    "market_value": ("Marktwert", "mdi:currency-eur", "€"),
    "elf_der_woche": ("Elf der Woche – Karriere", "mdi:star-circle", None),
    "elf_der_woche_saison": ("Elf der Woche – Saison", "mdi:star", None),
    "manual_goals": ("Eigene Tore", "mdi:soccer", None),
    "manual_assists": ("Eigene Vorlagen", "mdi:shoe-cleat", None),
    "goals_difference": ("Tore – Differenz eigene zu Internet", "mdi:compare", None),
    "assists_difference": ("Vorlagen – Differenz eigene zu Internet", "mdi:compare", None),
}

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(FootballPlayerSensor(coordinator, entry, key, desc) for key, desc in SENSORS.items())

class FootballPlayerSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    def __init__(self, coordinator, entry, key, description):
        super().__init__(coordinator)
        self.entry = entry
        label, icon, unit = description
        self.key = key
        self._attr_name = label
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_icon = icon
        self._attr_native_unit_of_measurement = unit
        if key == "market_value":
            from homeassistant.components.sensor import SensorStateClass
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        options = self.entry.options
        if self.key == "manual_goals":
            return int(options.get("manual_goals", 0))
        if self.key == "manual_assists":
            return int(options.get("manual_assists", 0))
        if self.key == "elf_der_woche":
            return int(options.get("elf_der_woche_total", 23))
        if self.key == "elf_der_woche_saison":
            return int(options.get("elf_der_woche_season", 4))
        if self.key == "goals_difference":
            external = data.get("goals")
            return int(options.get("manual_goals", 0)) - int(external) if external is not None else None
        if self.key == "assists_difference":
            external = data.get("assists")
            return int(options.get("manual_assists", 0)) - int(external) if external is not None else None
        if self.key == "goals" and data:
            # Defensive source-of-truth: the entity state must expose the
            # highest verified current-season total, not a league-only value.
            candidates = [
                data.get("rwe_goals"),
                data.get("transfermarkt_goals"),
                data.get("fupa_goals"),
                data.get("goals"),
            ]
            values = [int(v) for v in candidates if v is not None]
            return max(values) if values else None
        return data.get(self.key) if data else None

    @property
    def available(self):
        # Keep the last successful value visible during a transient refresh
        # failure. The coordinator retains its previous data until a new
        # successful update arrives.
        return self.coordinator.data is not None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        options = self.entry.options
        manual_season = options.get("manual_season", "2026/27")
        manual_club = options.get("manual_club", "Sportfreunde Siegen")
        manual_goals = int(options.get("manual_goals", 0))
        manual_assists = int(options.get("manual_assists", 0))

        # Keep each entity's attributes narrowly scoped. Home Assistant's
        # recorder refuses attribute payloads larger than 16 KiB; the previous
        # implementation copied the complete diagnostic payload to every sensor.
        if self.key in ("elf_der_woche", "elf_der_woche_saison"):
            return {
                "player": "Elias Huth", "source": "FuPa",
                "source_url": "https://www.fupa.net/player/elias-huth-277645",
                "scope": "Karriere" if self.key == "elf_der_woche" else "Sportfreunde Siegen · Saison 2026/27",
                "verified_baseline": True,
                "automatic_detail_refresh": False,
            }

        if self.key == "market_value":
            history = data.get("market_value_history", []) or []
            return {
                "market_value_source": data.get("market_value_source"),
                "market_value_checked_at": data.get("market_value_checked_at"),
                "market_value_error": data.get("market_value_error"),
                "market_value_history": history[-120:],
            }

        if self.key in ("manual_goals", "manual_assists"):
            return {
                "player": "Elias Huth", "club": manual_club,
                "manual_season": manual_season,
                "manual_goals": manual_goals, "manual_assists": manual_assists,
                "manual_updated_at": options.get("manual_updated_at"),
            }

        if self.key == "goals_difference":
            external = data.get("goals")
            return {"manual_goals": manual_goals, "comparison_goals": external,
                    "comparison_source": data.get("primary_source")}
        if self.key == "assists_difference":
            external = data.get("assists")
            return {"manual_assists": manual_assists, "comparison_assists": external,
                    "comparison_source": data.get("primary_source")}

        if self.key != "goals":
            return {}

        # The Glass Card reads its shared player/season metadata from the goals
        # entity. Keep only card-facing fields here; omit verbose API diagnostics.
        career_records = []
        for row in (data.get("career_records", []) or [])[-100:]:
            career_records.append({k: row.get(k) for k in (
                "season", "club", "appearances", "goals", "assists", "minutes",
                "yellow_cards", "yellow_red_cards", "red_cards", "source",
                "data_available"
            ) if k in row})

        def season_key(value):
            value = str(value or "").strip()
            return f"20{value}" if len(value) == 5 and value[2] == "/" else value

        current_rows = [r for r in career_records
                        if str(r.get("club", "")).casefold() == manual_club.casefold()
                        and season_key(r.get("season")) == season_key(manual_season)]
        def sum_field(field):
            vals = [r.get(field) for r in current_rows if r.get(field) is not None]
            return sum(vals) if vals else None

        return {
            "player": "Elias Huth", "club": manual_club,
            "season": manual_season, "scope": data.get("scope"),
            "manual_season": manual_season,
            "manual_goals": manual_goals, "manual_assists": manual_assists,
            "manual_updated_at": options.get("manual_updated_at"),
            "external_goals_rwe": data.get("rwe_goals", data.get("goals")),
            "external_goals_transfermarkt": data.get("transfermarkt_goals"),
            "external_assists_rwe": data.get("rwe_assists"),
            "external_assists_transfermarkt": data.get("transfermarkt_assists"),
            "external_goals_fupa": data.get("fupa_goals"),
            "external_assists_fupa": data.get("fupa_assists"),
            "fupa_source": data.get("fupa_source"),
            "fupa_source_url": data.get("fupa_source_url"),
            "fupa_status": data.get("fupa_status"),
            "goals_source_values": data.get("goals_source_values", {}),
            "assist_source_values": data.get("assist_source_values", {}),
            "rwe_career_season_appearances": sum_field("appearances"),
            "rwe_career_season_goals": sum_field("goals"),
            "rwe_career_season_assists": sum_field("assists"),
            "rwe_career_season_row_count": len(current_rows),
            "rwe_career_season_rows": current_rows,
            "comparison_goals": max(
                int(v) for v in (
                    data.get("rwe_goals"), data.get("transfermarkt_goals"),
                    data.get("fupa_goals"), data.get("goals")
                ) if v is not None
            ) if any(v is not None for v in (
                data.get("rwe_goals"), data.get("transfermarkt_goals"),
                data.get("fupa_goals"), data.get("goals")
            )) else None,
            "comparison_assists": data.get("assists"),
            "comparison_source": data.get("primary_source") or "Transfermarkt REST API",
            "goals_difference_rwe": manual_goals - data.get("rwe_goals", data.get("goals")) if data.get("rwe_goals", data.get("goals")) is not None else None,
            "goals_difference_transfermarkt": manual_goals - data["transfermarkt_goals"] if data.get("transfermarkt_goals") is not None else None,
            "goals_difference_comparison": manual_goals - data.get("goals") if data.get("goals") is not None else None,
            "assists_difference_comparison": manual_assists - data.get("assists") if data.get("assists") is not None else None,
            "career_records": career_records,
            "career_clubs": data.get("career_clubs", []) or [],
            "career_status": data.get("career_status", "unavailable"),
            "career_source": data.get("career_source"),
            "last_updated": data.get("last_updated"),
            "source": data.get("primary_source", "Transfermarkt REST API"),
            "transfermarkt_status": data.get("transfermarkt_status"),
            "transfermarkt_assists": data.get("transfermarkt_assists"),
            "assists_is_minimum": data.get("assists_is_minimum"),
            "assists_coverage": data.get("assists_coverage"),
            "goals_source_errors": data.get("goals_source_errors", {}),
            "assist_source_errors": data.get("assist_source_errors", {}),
        }
