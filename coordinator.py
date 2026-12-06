"""Multi-source season statistics.

Goals and appearances/minutes come from the RWE-Portal season row for the
current club. Assists are checked independently against RWE, Sport.de and
Fussballeuropa. Values from different sites are NOT added because they can
describe the same assist. The highest independently observed value is
published as a lower bound when providers disagree or have incomplete scope.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CLUB_NAME, FUSSBALLEUROPA_ASSISTS_URL, PLAYER_NAME, RWE_STATS_URL,
    SEASON, SPORTDE_ASSISTS_URL, DFB_PLAYER_URL,
    TRANSFERMARKT_PROFILE_URL, RWE_CAREER_URL, DEFAULT_PAUSE_RWE,
)

_LOGGER = logging.getLogger(__name__)


def _int_from_cell(text: str):
    cleaned = text.replace("’", "").replace("'", "").replace("′", "")
    match = re.search(r"(?<!\d)(\d{1,3}(?:\.\d{3})*|\d+)(?!\d)", cleaned)
    return int(match.group(1).replace(".", "")) if match else None



def parse_market_value(html: str, source: str) -> dict:
    """Extract a market value as a numeric EUR amount for HA statistics."""
    soup = BeautifulSoup(html, "html.parser")
    text = re.sub(r"\s+", " ", " ".join(soup.stripped_strings)).strip()
    amount = r"([0-9]+(?:[.,][0-9]+)?\s*(?:Tsd\.?|Mio\.?)?\s*€)"
    patterns = [
        r"Marktwert\s*:?\s*" + amount,
        amount + r".{0,100}?Marktwert",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            continue
        displayed = re.sub(r"\s+", " ", match.group(1)).strip()
        number_match = re.search(r"([0-9]+(?:[.,][0-9]+)?)", displayed)
        if not number_match:
            continue
        raw_number = number_match.group(1)
        if "," in raw_number:
            number = float(raw_number.replace(".", "").replace(",", "."))
        elif "." in raw_number and len(raw_number.rsplit(".", 1)[-1]) == 3 and not re.search(r"mio|tsd", displayed, re.IGNORECASE):
            number = float(raw_number.replace(".", ""))
        else:
            number = float(raw_number)
        if "mio" in displayed.casefold():
            number *= 1_000_000
        elif "tsd" in displayed.casefold():
            number *= 1_000
        return {
            "market_value": int(round(number)),
            "market_value_display": displayed,
            "market_value_source": source,
            "market_value_checked_at": datetime.now(ZoneInfo("Europe/Berlin")).isoformat(),
        }
    raise ValueError("Marktwert auf der Profilseite nicht gefunden")


def parse_market_value_history(html: str, source: str = "RWE-Portal") -> list[dict]:
    """Parse dated market-value changes from the player's RWE profile history."""
    soup = BeautifulSoup(html, "html.parser")
    text = "\n".join(s.strip() for s in soup.stripped_strings)
    # The portal exposes a dated list: DD.MM.YYYY | 250 Tsd. €
    pattern = re.compile(
        r"(?P<date>\d{2}\.\d{2}\.\d{4})\s*[|｜]\s*"
        r"(?P<amount>\d+(?:[.,]\d+)?)\s*(?P<scale>Tsd\.?|Mio\.?)\s*€",
        re.IGNORECASE,
    )
    values = []
    seen = set()
    for match in pattern.finditer(text):
        date = datetime.strptime(match.group("date"), "%d.%m.%Y").date().isoformat()
        raw = match.group("amount").replace(",", ".")
        amount = float(raw)
        scale = match.group("scale").casefold()
        amount *= 1_000_000 if scale.startswith("mio") else 1_000
        if date in seen:
            continue
        seen.add(date)
        values.append({"date": date, "value": int(round(amount)), "source": source})
    values.sort(key=lambda item: item["date"])
    return values

def parse_rwe_season(html: str) -> dict:
    """Parse RWE season summary (all competitions for this club)."""
    soup = BeautifulSoup(html, "html.parser")
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 7:
            continue
        vals = [cell.get_text(" ", strip=True) for cell in cells]
        row_text = " ".join(vals).casefold()
        if SEASON not in row_text or CLUB_NAME.casefold() not in row_text:
            continue
        # Table layout: season, club, appearances, starts, minutes, goals,
        # joker goals, assists, hat-tricks, cards...
        nums = [_int_from_cell(v) for v in vals[2:]]
        if len(nums) < 6 or any(v is None for v in nums[:6]):
            continue
        appearances, starts, minutes, goals, joker_goals, assists = nums[:6]
        # RWE season table columns after assists: hat-tricks, yellow cards, red cards.
        yellow_cards = nums[7] if len(nums) > 7 else None
        red_cards = nums[8] if len(nums) > 8 else None
        return {
            "appearances": appearances,
            "starts": starts,
            "minutes": minutes,
            "goals": goals,
            "rwe_assists": assists,
            "yellow_cards": yellow_cards,
            "red_cards": red_cards,
            "yellow_red_cards": None,
            "rwe_source": "RWE-Portal",
            "rwe_source_url": RWE_STATS_URL,
        }
    raise ValueError("Saisonzeile 2026/27 für Sportfreunde Siegen nicht gefunden.")





def parse_rwe_career_cards(html: str) -> dict:
    """Parse season disciplinary totals from RWE career table (Transfermarkt season sums)."""
    soup = BeautifulSoup(html, "html.parser")
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        vals = [cell.get_text(" ", strip=True) for cell in cells]
        row_text = " ".join(vals).casefold()
        if ("26/27" not in row_text and SEASON not in row_text):
            continue
        if "siegen" not in row_text:
            continue
        # Table: season, club, appearances, goals, assists, yellow, yellow-red, red, minutes...
        nums = [_int_from_cell(v) for v in vals[2:]]
        if len(nums) >= 8 and all(v is not None for v in nums[:8]):
            return {
                "appearances": nums[0],
                "goals": nums[1],
                "assists": nums[2],
                "yellow_cards": nums[3],
                "yellow_red_cards": nums[4],
                "red_cards": nums[5],
                "cards_source": "RWE-Karrieretabelle (Saisonsummen laut Transfermarkt)",
                "cards_source_url": RWE_CAREER_URL,
            }
    raise ValueError("Saisonzeile 2026/27 für Kartenwerte in der RWE-Karrieretabelle nicht gefunden.")


def parse_transfermarkt_season(html: str) -> dict:
    """Parse Transfermarkt's season totals, preferring the explicit 'Insgesamt' row.

    Transfermarkt's Leistungsdaten table lists one row per competition and a
    separate total row. Summing competition rows can double-count when the
    page layout already contains combined totals, so use the explicit total
    row whenever it is available. The first three numeric cells after the
    label are appearances, goals and assists (as shown in the table header).
    """
    soup = BeautifulSoup(html, "html.parser")

    def _result(appearances, goals, assists, status):
        return {
            "transfermarkt_appearances": appearances,
            "transfermarkt_goals": goals,
            "transfermarkt_assists": assists,
            "transfermarkt_source": "Transfermarkt",
            "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL,
            "transfermarkt_status": status,
        }

    # Prefer the explicit total row. On the player's profile page the
    # Leistungsdaten table is already scoped to this player/selected season;
    # the total row itself does not repeat the season or club name.
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 4:
            continue
        vals = [cell.get_text(" ", strip=True) for cell in cells]
        label = " ".join(vals[:2]).casefold()
        if "insgesamt" not in label:
            continue
        nums = [_int_from_cell(value) for value in vals[1:]]
        nums = [value for value in nums if value is not None]
        if len(nums) >= 3:
            return _result(nums[0], nums[1], nums[2], "ok_total_row")

    # Compatibility fallback for pages/markup versions without a total row:
    # use a single matching season+club row, never sum competition rows.
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        vals = [cell.get_text(" ", strip=True) for cell in cells]
        row_text = " ".join(vals).casefold()
        if ("26/27" not in row_text and SEASON.casefold() not in row_text):
            continue
        if "siegen" not in row_text or "insgesamt" in row_text:
            continue
        nums = [_int_from_cell(value) for value in vals[2:]]
        nums = [value for value in nums if value is not None]
        if len(nums) >= 3:
            return _result(nums[0], nums[1], nums[2], "ok_season_row")

    raise ValueError("Transfermarkt-Gesamtsumme für Saison 2026/27 nicht gefunden.")


def parse_rwe_career_season(html: str) -> dict:
    """Read the Transfermarkt-derived season sum mirrored in RWE career table."""
    soup = BeautifulSoup(html, "html.parser")
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        vals = [cell.get_text(" ", strip=True) for cell in cells]
        row_text = " ".join(vals).casefold()
        if ("26/27" in row_text or SEASON in row_text) and "siegen" in row_text:
            # Career table layout: season, club, appearances, goals, assists, cards...
            nums = [_int_from_cell(v) for v in vals[2:]]
            nums = [n for n in nums if n is not None]
            if len(nums) >= 3:
                return {
                    "transfermarkt_appearances": nums[0],
                    "transfermarkt_goals": nums[1],
                    "transfermarkt_assists": nums[2],
                    "transfermarkt_source": "RWE-Karrieretabelle (Transfermarkt-Saisonsummen)",
                    "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL,
                    "transfermarkt_status": "fallback_mirror",
                }
    raise ValueError("Transfermarkt-Saisonwerte in RWE-Karrieretabelle nicht gefunden.")

def parse_dfb_season(html: str) -> dict:
    """Parse Elias Huth's current Regionalliga West row from the DFB profile.

    Keep DFB values separate: this is league-only data and must not be added
    to RWE's all-competition season totals.
    """
    soup = BeautifulSoup(html, "html.parser")
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        vals = [cell.get_text(" ", strip=True) for cell in cells]
        row_text = " ".join(vals).casefold()
        if "regionalliga west" not in row_text or "sportfreunde siegen" not in row_text:
            continue
        # The DFB profile row contains the club/competition, appearances,
        # dates, then the match result and disciplinary columns. Retain the
        # final three numeric columns as yellow, yellow-red and red cards.
        nums = [_int_from_cell(v) for v in vals]
        nums = [n for n in nums if n is not None]
        if len(nums) >= 4:
            return {
                "dfb_appearances": nums[0],
                "dfb_yellow_cards": nums[-3],
                "dfb_yellow_red_cards": nums[-2],
                "dfb_red_cards": nums[-1],
                "dfb_source": "DFB-Datencenter",
                "dfb_source_url": DFB_PLAYER_URL,
                "dfb_status": "ok",
            }
    raise ValueError("Aktuelle DFB-Zeile für Regionalliga West / Sportfreunde Siegen nicht gefunden.")

def parse_assist_rank(html: str, source: str) -> int | None:
    """Extract Elias Huth's assist count from a ranking table."""
    soup = BeautifulSoup(html, "html.parser")
    for row in soup.find_all(["tr", "li"]):
        text = " ".join(row.stripped_strings)
        low = text.casefold()
        if "elias huth" not in low:
            continue
        # Ensure this is the current player's team row, not a historical mention.
        if "siegen" not in low:
            continue
        cells = row.find_all(["td", "th"], recursive=False)
        if cells:
            # Fussballeuropa columns: rank, player, club, position,
            # appearances, minutes, total assists, assists per 90.
            # Sport.de places the sum in the final column.
            target_cells = cells[-2:-1] if source == "fussballeuropa" and len(cells) >= 2 else cells[-1:]
            numeric = [_int_from_cell(c.get_text(" ", strip=True)) for c in target_cells]
            numeric = [n for n in numeric if n is not None]
            if numeric:
                return numeric[0]
        # Fallback for a compact row, taking the final integer.
        numeric = [_int_from_cell(part) for part in re.findall(r"\d+(?:[.,]\d+)?", text)]
        numeric = [n for n in numeric if n is not None]
        if numeric:
            return numeric[-1]
    return None


CAREER_CLUBS = [
 {"club":"Germania Großwelzheim","level":"Jugend","seasons":[]},
 {"club":"Kickers Offenbach","level":"Jugend","seasons":[]},
 {"club":"Bayern Alzenau","level":"Jugend","seasons":[]},
 {"club":"Eintracht Frankfurt","level":"Jugend","seasons":[]},
 {"club":"FSV Frankfurt U17","level":"Jugend","seasons":["13/14"]},
 {"club":"FSV Frankfurt U19","level":"Jugend","seasons":[]},
 {"club":"Hannover 96 U19","level":"Jugend","seasons":["15/16"]},
 {"club":"Hannover 96 II","level":"Herren II","seasons":["15/16","16/17"]},
 {"club":"Hannover 96","level":"Senioren","seasons":["16/17"]},
 {"club":"FC Rot-Weiß Erfurt","level":"Senioren","seasons":["17/18"]},
 {"club":"1. FC Kaiserslautern","level":"Senioren","seasons":["18/19","19/20","20/21","21/22"]},
 {"club":"FSV Zwickau","level":"Senioren","seasons":["19/20"]},
 {"club":"1. FC Kaiserslautern II","level":"Herren II","seasons":["21/22"]},
 {"club":"Hallescher FC","level":"Senioren","seasons":["21/22"]},
 {"club":"FC Erzgebirge Aue","level":"Senioren","seasons":["22/23"]},
 {"club":"SSV Jahn Regensburg","level":"Senioren","seasons":["23/24","24/25"]},
 {"club":"SSV Jahn Regensburg II","level":"Herren II","seasons":["24/25"]},
 {"club":"Vitesse Arnheim","level":"Senioren","seasons":["25/26"]},
 {"club":"Sportfreunde Siegen","level":"Senioren","seasons":["26/27"]},
]

def parse_career_history(html: str) -> dict:
    """Extract per-season career totals; missing rows are not converted to zero."""
    soup = BeautifulSoup(html, "html.parser")
    records = []
    for row in soup.find_all("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 8:
            continue
        vals = [c.get_text(" ", strip=True) for c in cells]
        season, club = vals[0].strip(), vals[1].strip()
        if not re.fullmatch(r"\d{2}/\d{2}", season) or not club:
            continue
        nums = [_int_from_cell(v) for v in vals[2:]]
        if len(nums) < 7 or any(v is None for v in nums[:7]):
            continue
        a,g,ass,y,yr,r,m = nums[:7]
        records.append({"season":season,"club":club,"appearances":a,"goals":g,
          "assists":ass,"yellow_cards":y,"yellow_red_cards":yr,"red_cards":r,
          "minutes":m,"data_available":True,
          "source":"RWE-Portal-Karrieretabelle (Saisonsummen laut Transfermarkt)"})
    # The portal's published rows include these junior seasons; preserve them
    # explicitly as a fallback if a markup change prevents row extraction.
    known = [
      {"season":"13/14","club":"FSV Frankfurt U17","appearances":24,"goals":11,"assists":1,"yellow_cards":5,"yellow_red_cards":0,"red_cards":0,"minutes":1927},
      {"season":"15/16","club":"Hannover 96 U19","appearances":23,"goals":13,"assists":2,"yellow_cards":1,"yellow_red_cards":0,"red_cards":0,"minutes":1655},
    ]
    keys={(r['season'],r['club'].casefold()) for r in records}
    for r in known:
        if (r['season'],r['club'].casefold()) not in keys:
            records.append({**r,"data_available":True,"source":"RWE-Portal-Karrieretabelle"})
    for c in CAREER_CLUBS:
        c["data_available"] = any(r["club"].casefold()==c["club"].casefold() for r in records)
    records.sort(key=lambda r:(r["season"],r["club"]))
    return {"career_records":records,"career_clubs":CAREER_CLUBS,
            "career_source":"RWE-Portal-Karrieretabelle","career_source_url":RWE_CAREER_URL,
            "career_status":"ok" if records else "unavailable"}


class FootballPlayerCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, url, interval, pause_rwe=DEFAULT_PAUSE_RWE, source_dfb=True, source_transfermarkt=True):
        self.session = async_get_clientsession(hass)
        self.rwe_url = url
        self.pause_rwe = pause_rwe
        self.source_dfb = source_dfb
        self.source_transfermarkt = source_transfermarkt
        super().__init__(hass, _LOGGER, name="Football Player - Elias Huth", update_interval=interval)

    async def _get_text(self, url):
        # Use the normal Home Assistant HTTP client without browser impersonation.
        async with self.session.get(url, timeout=25) as response:
            response.raise_for_status()
            return await response.text()

    async def _async_update_data(self):
        if self.pause_rwe:
            return await self._async_update_without_rwe()
        return await self._async_update_with_rwe()

    async def _async_update_without_rwe(self):
        """Fetch only independent providers; never contact the RWE portal."""
        now = datetime.now(ZoneInfo("Europe/Berlin")).isoformat()
        result = {
            "goals": None, "appearances": None, "minutes": None,
            "yellow_cards": None, "yellow_red_cards": None, "red_cards": None,
            "rwe_assists": None, "rwe_status": "paused",
            "rwe_error": "RWE-Abfragen sind vorübergehend deaktiviert (HTTP-502-Schutz).",
            "career_records": [], "career_clubs": CAREER_CLUBS,
            "career_status": "paused", "career_source": "RWE-Portal (pausiert)",
            "market_value_history": [], "market_value_status": "independent_sources_only",
        }

        provider_values, provider_errors = {}, {}
        for key, url in (("sportde", SPORTDE_ASSISTS_URL),
                         ("fussballeuropa", FUSSBALLEUROPA_ASSISTS_URL)):
            try:
                html = await self._get_text(url)
                value = parse_assist_rank(html, key)
                if value is not None:
                    provider_values[key] = value
                else:
                    provider_errors[key] = "Spielerzeile nicht gefunden"
            except Exception as err:
                provider_errors[key] = str(err)

        dfb_data = {"dfb_status": "disabled", "dfb_source": "DFB-Datencenter", "dfb_source_url": DFB_PLAYER_URL}
        if self.source_dfb:
            try:
                dfb_html = await self._get_text(DFB_PLAYER_URL)
                dfb_data = parse_dfb_season(dfb_html)
                dfb_data["dfb_checked_at"] = now
            except Exception as err:
                dfb_data = {"dfb_status": "unavailable", "dfb_error": str(err),
                            "dfb_source": "DFB-Datencenter", "dfb_source_url": DFB_PLAYER_URL,
                            "dfb_checked_at": now}

        tm_data = {"transfermarkt_status": "disabled", "transfermarkt_source": "Transfermarkt", "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL}
        if self.source_transfermarkt:
            try:
                tm_html = await self._get_text(TRANSFERMARKT_PROFILE_URL)
                tm_data = parse_transfermarkt_season(tm_html)
                try:
                    tm_data.update(parse_market_value(tm_html, "Transfermarkt"))
                except Exception as market_err:
                    tm_data["market_value_error"] = str(market_err)
            except Exception as tm_err:
                tm_data = {"transfermarkt_status": "unavailable",
                           "transfermarkt_error": str(tm_err),
                           "transfermarkt_source": "Transfermarkt",
                           "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL}

        observed = list(provider_values.values())
        if tm_data.get("transfermarkt_assists") is not None:
            observed.append(tm_data["transfermarkt_assists"])
        assists_minimum = max(observed) if observed else None
        result.update(dfb_data)
        result.update(tm_data)
        result.update({
            "assists": assists_minimum,
            "assists_is_minimum": True,
            "assists_coverage": "Nur unabhängige externe Quellen; RWE-Portal pausiert.",
            "assist_sources": [k for k, v in provider_values.items() if v > 0],
            "assist_source_values": provider_values,
            "assist_source_errors": provider_errors,
            "scorer_points_minimum": None,
            "season": SEASON,
            "scope": "Unabhängige Quellen; RWE-Gesamtdaten vorübergehend pausiert",
            "rwe_paused": True,
            "last_updated": now,
        })
        return result

    async def _async_update_with_rwe(self):
        try:
            rwe_html = await self._get_text(self.rwe_url)
            base = parse_rwe_season(rwe_html)
            try:
                career_html = await self._get_text(RWE_CAREER_URL)
                career_data = parse_career_history(career_html)
            except Exception as career_err:
                _LOGGER.warning("Karrierehistorie konnte nicht geladen werden: %s", career_err)
                career_data = {"career_records": [], "career_clubs": CAREER_CLUBS,
                               "career_status": "unavailable", "career_error": str(career_err)}
            # RWE's career table explicitly labels season card totals as
            # Transfermarkt sums; use it for cards because the stats table's
            # event-derived card counts may be incomplete.
            try:
                career_html = await self._get_text(RWE_CAREER_URL)
                card_data = parse_rwe_career_cards(career_html)
                base.update({
                    "yellow_cards": card_data["yellow_cards"],
                    "yellow_red_cards": card_data["yellow_red_cards"],
                    "red_cards": card_data["red_cards"],
                    "cards_source": card_data["cards_source"],
                    "cards_source_url": card_data["cards_source_url"],
                })
            except Exception as card_err:
                base["cards_source"] = "RWE-Portal Statistik (Fallback)"
                base["cards_source_error"] = str(card_err)

            provider_values = {}
            provider_errors = {}
            for key, url in (
                ("sportde", SPORTDE_ASSISTS_URL),
                ("fussballeuropa", FUSSBALLEUROPA_ASSISTS_URL),
            ):
                try:
                    html = await self._get_text(url)
                    value = parse_assist_rank(html, key)
                    if value is not None:
                        provider_values[key] = value
                    else:
                        provider_errors[key] = "Spielerzeile nicht gefunden"
                except Exception as err:
                    provider_errors[key] = str(err)

            # DFB is a league-only cross-check. Keep its values separate
            # from RWE's all-competition season totals.
            dfb_data = {"dfb_status": "disabled", "dfb_source": "DFB-Datencenter", "dfb_source_url": DFB_PLAYER_URL}
            if self.source_dfb:
                dfb_data = {}
                try:
                    dfb_html = await self._get_text(DFB_PLAYER_URL)
                    dfb_data = parse_dfb_season(dfb_html)
                    dfb_data["dfb_checked_at"] = datetime.now(ZoneInfo("Europe/Berlin")).isoformat()
                    dfb_data["dfb_discrepancies"] = {
                        "appearances": {
                            "rwe_all_competitions": base.get("appearances"),
                            "dfb_league_only": dfb_data.get("dfb_appearances"),
                        },
                        "yellow_cards": {
                            "rwe_all_competitions": base.get("yellow_cards"),
                            "dfb_league_only": dfb_data.get("dfb_yellow_cards"),
                        },
                        "yellow_red_cards": {
                            "rwe_all_competitions": base.get("yellow_red_cards"),
                            "dfb_league_only": dfb_data.get("dfb_yellow_red_cards"),
                        },
                        "red_cards": {
                            "rwe_all_competitions": base.get("red_cards"),
                            "dfb_league_only": dfb_data.get("dfb_red_cards"),
                        },
                    }
                except Exception as err:
                    dfb_data = {
                        "dfb_status": "unavailable",
                        "dfb_error": str(err),
                        "dfb_source": "DFB-Datencenter",
                        "dfb_source_url": DFB_PLAYER_URL,
                        "dfb_checked_at": datetime.now(ZoneInfo("Europe/Berlin")).isoformat(),
                    }

            # RWE mirrors the complete dated market-value history; keep it separate
            # from the current numeric sensor state so old points can populate the graph.
            market_history = []
            try:
                market_history_html = await self._get_text(RWE_CAREER_URL)
                market_history = parse_market_value_history(market_history_html, "RWE-Portal")
            except Exception as history_err:
                _LOGGER.warning("Marktwert-Historie konnte nicht geladen werden: %s", history_err)

            # Transfermarkt profile: try the requested page first. Transfermarkt
            # may block automated requests; in that case use the RWE career table,
            # which mirrors Transfermarkt season totals, and mark the fallback.
            tm_data = {"transfermarkt_status": "disabled", "transfermarkt_source": "Transfermarkt", "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL}
            if self.source_transfermarkt:
                tm_data = {}
                try:
                    tm_html = await self._get_text(TRANSFERMARKT_PROFILE_URL)
                    tm_data = parse_transfermarkt_season(tm_html)
                    try:
                        tm_data.update(parse_market_value(tm_html, "Transfermarkt"))
                    except Exception as market_err:
                        tm_data["market_value_error"] = str(market_err)
                except Exception as tm_err:
                    try:
                        career_html = await self._get_text(RWE_CAREER_URL)
                        tm_data = parse_rwe_career_season(career_html)
                        tm_data["transfermarkt_direct_error"] = str(tm_err)
                        try:
                            tm_data.update(parse_market_value(career_html, "RWE-Portal"))
                        except Exception as market_err:
                            tm_data["market_value_error"] = str(market_err)
                    except Exception as mirror_err:
                        tm_data = {
                            "transfermarkt_status": "unavailable",
                            "transfermarkt_error": str(tm_err),
                            "transfermarkt_fallback_error": str(mirror_err),
                            "transfermarkt_source": "Transfermarkt",
                            "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL,
                        }

            if market_history:
                latest_market = market_history[-1]
                tm_data["market_value"] = latest_market["value"]
                tm_data["market_value_display"] = f"{latest_market['value'] // 1000} Tsd. €"
                tm_data["market_value_source"] = latest_market["source"]
                tm_data["market_value_checked_at"] = datetime.now(ZoneInfo("Europe/Berlin")).isoformat()
                tm_data["market_value_history"] = market_history

            # Do not sum cross-provider counts: sources overlap. The current
            # external rankings are league-only; they prove a minimum, not a
            # complete all-competitions total.
            observed = [base["rwe_assists"], *provider_values.values()]
            if tm_data.get("transfermarkt_assists") is not None:
                observed.append(tm_data["transfermarkt_assists"])
            assists_minimum = max(observed) if observed else None
            confirmed_assist_sources = [
                name for name, value in provider_values.items() if value > 0
            ]
            all_sources_complete = False  # no reliable all-competitions assist feed

            return {
                **base,
                **dfb_data,
                **career_data,
                **tm_data,
                "assists": assists_minimum,
                "assists_is_minimum": not all_sources_complete,
                "assists_coverage": (
                    "Mindestens; externe Rankings decken derzeit nur die Liga ab. "
                    "Pokal- und Testspiel-Assists sind nicht vollständig verifiziert."
                ),
                "assist_sources": confirmed_assist_sources,
                "assist_source_values": provider_values,
                "transfermarkt_assists": tm_data.get("transfermarkt_assists"),
                "transfermarkt_status": tm_data.get("transfermarkt_status"),
                "transfermarkt_source": tm_data.get("transfermarkt_source"),
                "transfermarkt_error": tm_data.get("transfermarkt_error"),
                "transfermarkt_direct_error": tm_data.get("transfermarkt_direct_error"),
                "assist_source_errors": provider_errors,
                "scorer_points_minimum": base["goals"] + assists_minimum
                    if assists_minimum is not None else None,
                "season": SEASON,
                "scope": "Alle Spiele: Liga, Pokal, Freundschafts- und Testspiele",
                "last_updated": datetime.now(ZoneInfo("Europe/Berlin")).isoformat(),
            }
        except Exception as err:
            raise UpdateFailed(f"Spielerstatistik konnte nicht aktualisiert werden: {err}") from err
