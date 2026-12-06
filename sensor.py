"""Sensors for Football Player Stats."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

SENSORS = {
    "goals": ("Tore – alle Spiele", "mdi:soccer", None),
    "assists": ("Assists – mindestens", "mdi:shoe-cleat", None),
    "scorer_points_minimum": ("Scorerpunkte – mindestens", "mdi:chart-line", None),
    "appearances": ("Einsätze – alle Spiele", "mdi:calendar-check", None),
    "minutes": ("Spielminuten – alle Spiele", "mdi:clock-outline", UnitOfTime.MINUTES),
    "yellow_cards": ("Gelbe Karten – alle Spiele", "mdi:card", None),
    "red_cards": ("Rote Karten – alle Spiele", "mdi:card", None),
    "yellow_red_cards": ("Gelb-Rote Karten – alle Spiele", "mdi:card-account-details", None),
    "market_value": ("Marktwert", "mdi:currency-eur", "€"),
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
        if self.key == "goals_difference":
            external = data.get("goals")
            return int(options.get("manual_goals", 0)) - int(external) if external is not None else None
        if self.key == "assists_difference":
            external = data.get("assists")
            return int(options.get("manual_assists", 0)) - int(external) if external is not None else None
        return data.get(self.key) if data else None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        options = self.entry.options
        manual_season = options.get("manual_season", "2026/27")
        manual_club = options.get("manual_club", "Sportfreunde Siegen")
        manual_goals = int(options.get("manual_goals", 0))
        manual_assists = int(options.get("manual_assists", 0))
        career_records = [dict(row) for row in data.get("career_records", [])]
        # Merge manual goals/assists into the matching career row without
        # replacing appearances, minutes, cards, or source metadata.
        season_short = manual_season.replace("20", "")
        matching = next((row for row in career_records
                         if row.get("season") in (manual_season, season_short)
                         and row.get("club", "").casefold() == manual_club.casefold()), None)
        if matching is None:
            matching = {"season": season_short, "club": manual_club,
                        "data_available": True, "source": "Manuell gepflegt"}
            career_records.append(matching)
        matching.update({"goals": manual_goals, "assists": manual_assists,
                         "manual_goals": manual_goals, "manual_assists": manual_assists,
                         "manual_values": True})
        return {
            "player": "Elias Huth", "club": manual_club,
            "season": manual_season, "scope": data.get("scope"),
            "manual_season": manual_season,
            "manual_goals": manual_goals,
            "manual_assists": manual_assists,
            "manual_updated_at": self.entry.options.get("manual_updated_at"),
            "external_goals_rwe": data.get("goals"),
            "external_goals_transfermarkt": data.get("transfermarkt_goals"),
            "external_assists_rwe": data.get("rwe_assists"),
            "external_assists_transfermarkt": data.get("transfermarkt_assists"),
            "external_assists_minimum": data.get("assists"),
            "goals_difference_rwe": manual_goals - data["goals"] if data.get("goals") is not None else None,
            "goals_difference_transfermarkt": manual_goals - data["transfermarkt_goals"] if data.get("transfermarkt_goals") is not None else None,
            "assists_difference_minimum": manual_assists - data["assists"] if data.get("assists") is not None else None,
            "career_records": career_records,
            "last_updated": data.get("last_updated"),
            "source": "RWE-Portal + unabhängige Assist-Rankings",
            "assists_is_minimum": data.get("assists_is_minimum"),
            "assists_coverage": data.get("assists_coverage"),
            "assist_sources": data.get("assist_sources"),
            "assist_source_values": data.get("assist_source_values"),
            "assist_source_errors": data.get("assist_source_errors"),
            "dfb_status": data.get("dfb_status"),
            "dfb_source": data.get("dfb_source"),
            "dfb_source_url": data.get("dfb_source_url"),
            "dfb_checked_at": data.get("dfb_checked_at"),
            "dfb_error": data.get("dfb_error"),
            "dfb_appearances": data.get("dfb_appearances"),
            "dfb_yellow_cards": data.get("dfb_yellow_cards"),
            "dfb_yellow_red_cards": data.get("dfb_yellow_red_cards"),
            "dfb_red_cards": data.get("dfb_red_cards"),
            "dfb_discrepancies": data.get("dfb_discrepancies"),
            "transfermarkt_status": data.get("transfermarkt_status"),
            "transfermarkt_source": data.get("transfermarkt_source"),
            "transfermarkt_source_url": data.get("transfermarkt_source_url"),
            "transfermarkt_assists": data.get("transfermarkt_assists"),
            "transfermarkt_direct_error": data.get("transfermarkt_direct_error"),
            "transfermarkt_error": data.get("transfermarkt_error"),
            "cards_source": data.get("cards_source"),
            "cards_source_url": data.get("cards_source_url"),
            "cards_source_error": data.get("cards_source_error"),
            "career_records": career_records,
            "career_clubs": data.get("career_clubs", []),
            "career_status": data.get("career_status", "unavailable"),
            "career_source": data.get("career_source"),
            "career_source_url": data.get("career_source_url"),
            "career_error": data.get("career_error"),
            "market_value_history": data.get("market_value_history", []),
            "market_value_display": data.get("market_value_display"),
            "market_value_source": data.get("market_value_source"),
            "market_value_checked_at": data.get("market_value_checked_at"),
            "market_value_error": data.get("market_value_error"),
        }
