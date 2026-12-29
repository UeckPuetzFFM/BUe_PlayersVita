"""Multi-source season statistics.

Goals and assists use the highest independently observed provider value.
Provider totals are never added because they can describe overlapping matches.
FuPa's current-season profile row is treated as league-only; the scope is
retained in diagnostics so it is not mistaken for a full all-competitions sum.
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
    TRANSFERMARKT_PROFILE_URL, TRANSFERMARKT_PLAYER_ID, RWE_CAREER_URL, RWE_PROFILE_URL, DEFAULT_PAUSE_RWE,
    FUPA_PLAYER_URL,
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
    # The statistics page exposes date and amount as adjacent text nodes.
    # Depending on the HTML extraction, the visual pipe may be absent.
    pattern = re.compile(
        r"(?P<date>\d{2}\.\d{2}\.\d{4})"
        r"(?:\s*[|｜]\s*|\s+)"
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

    # Prefer the explicit total row. Transfermarkt markup can place the
    # "Insgesamt" label in a colspan cell or a dedicated first cell. Read
    # numeric values only from cells AFTER the label, and prefer the table
    # whose headers identify appearances/goals/assists. This avoids reading
    # unrelated numeric cells elsewhere on the profile.
    candidate_tables = []
    for table in soup.find_all("table"):
        header_text = " ".join(table.stripped_strings).casefold()
        if any(token in header_text for token in ("einsätze", "spiele", "tore", "vorlagen")):
            candidate_tables.append(table)
    for table in candidate_tables or soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = row.find_all(["td", "th"], recursive=False)
            if len(cells) < 2:
                continue
            vals = [cell.get_text(" ", strip=True) for cell in cells]
            label_index = next((i for i, value in enumerate(vals)
                                if "insgesamt" in value.casefold()), None)
            if label_index is None:
                continue
            nums = [_int_from_cell(value) for value in vals[label_index + 1:]]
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


def parse_fupa_season(html: str) -> dict:
    """Extract the current season's league figures from Elias Huth's FuPa profile.

    FuPa's player profile lists the current team/competition season followed by
    its own appearances, goals and assists. Career totals are deliberately
    ignored; they must never leak into the current-season card.
    """
    soup = BeautifulSoup(html, "html.parser")
    text = re.sub(r"\s+", " ", " ".join(soup.stripped_strings)).strip()
    # Example: "SF Siegen Regionalliga West 26/27 18 Spiele 9 Tore 7 Assists"
    pattern = re.compile(
        r"(?:SF\s+Siegen|Sportfreunde\s+Siegen)[^|]{0,100}?26/27\s+"
        r"(?P<appearances>\d+)\s+Spiele?\s+"
        r"(?P<goals>\d+)\s+Tore?\s+"
        r"(?P<assists>\d+)\s+Assists?",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        # FuPa may render the team label in a separate text node. Restrict the
        # fallback to the current-season marker and nearby figures.
        marker = re.search(r"Regionalliga\s+West\s+26/27", text, re.IGNORECASE)
        if marker:
            nearby = text[marker.end():marker.end() + 180]
            match = re.search(
                r"(?P<appearances>\d+)\s+Spiele?\s+"
                r"(?P<goals>\d+)\s+Tore?\s+"
                r"(?P<assists>\d+)\s+Assists?", nearby, re.IGNORECASE
            )
    if not match:
        raise ValueError("Aktuelle FuPa-Saisonzeile 2026/27 nicht gefunden")
    return {
        "fupa_appearances": int(match.group("appearances")),
        "fupa_goals": int(match.group("goals")),
        "fupa_assists": int(match.group("assists")),
        "fupa_source": "FuPa",
        "fupa_source_url": FUPA_PLAYER_URL,
        "fupa_status": "ok_league_row",
    }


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


def _tm_scalar(value):
    """Return a numeric scalar from SDK values without guessing missing data."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        match = re.search(r"-?\d+", value.replace(".", ""))
        return int(match.group()) if match else None
    if isinstance(value, dict):
        for key in ("value", "total", "count", "number"):
            if key in value:
                found = _tm_scalar(value[key])
                if found is not None:
                    return found
    return None


def _tm_name(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("name", "label", "value", "displayName"):
            if isinstance(value.get(key), str):
                return value[key]
    return ""


def _tm_dump(payload):
    """Convert SDK/Pydantic objects to JSON-compatible dictionaries."""
    if hasattr(payload, "model_dump"):
        return payload.model_dump(mode="json", by_alias=True)
    if hasattr(payload, "dict") and callable(payload.dict):
        return payload.dict(by_alias=True)
    return payload


def _tm_find_club_id(profile_payload):
    """Read the current club ID from a PlayerProfile SDK response."""
    data = _tm_dump(profile_payload)
    if not isinstance(data, dict):
        return None
    club = data.get("club")
    if isinstance(club, dict):
        value = club.get("id") or club.get("clubId")
        return str(value) if value is not None else None
    return None


def _tm_club_id(value):
    """Normalize club IDs from the API's string or object representations."""
    if isinstance(value, dict):
        value = value.get("id") or value.get("clubId") or value.get("club_id")
    return str(value).strip() if value is not None else None


def parse_transfermarkt_api_stats(
    payload, season="2026/27", club="Sportfreunde Siegen", club_id=None
):
    """Parse the documented REST PlayerStats response, one row per club/competition."""
    payload = _tm_dump(payload)
    if not isinstance(payload, dict):
        raise ValueError("Transfermarkt-API lieferte kein PlayerStats-Objekt")

    raw_rows = payload.get("stats")
    if not isinstance(raw_rows, list):
        raise ValueError(
            "Transfermarkt-Antwort enthält keine 'stats'-Liste; "
            f"vorhandene Felder: {', '.join(sorted(map(str, payload.keys())))}"
        )

    short_season = season.replace("20", "")
    # The REST API uses seasonId as the starting calendar year (e.g. "2026"
    # for the 2026/27 season), and clubId as a scalar string.
    season_start_year = season.split("/")[0].strip()
    # Keep a compact, lossless-enough view of the API row structure in entity
    # attributes. This is diagnostic only: it does not influence matching.
    def diagnostic_value(value, depth=0):
        if value is None or isinstance(value, (str, int, float, bool)):
            text = value
        elif isinstance(value, dict):
            if depth >= 2:
                text = {"_type": "object", "keys": sorted(map(str, value.keys()))}
            else:
                text = {str(k): diagnostic_value(v, depth + 1) for k, v in value.items()}
        elif isinstance(value, (list, tuple)):
            if depth >= 2:
                text = {"_type": "array", "length": len(value)}
            else:
                text = [diagnostic_value(v, depth + 1) for v in value[:10]]
        else:
            text = str(value)
        if isinstance(text, str) and len(text) > 240:
            return text[:237] + "..."
        return text

    api_rows_diagnostic = []
    raw_season_values = []
    raw_club_values = []
    raw_competition_values = []
    for index, row in enumerate(raw_rows):
        if not isinstance(row, dict):
            api_rows_diagnostic.append({"index": index, "row_type": type(row).__name__, "value": diagnostic_value(row)})
            continue
        api_rows_diagnostic.append({"index": index, "fields": diagnostic_value(row)})
        for key, value in row.items():
            key_norm = str(key).lower()
            if "season" in key_norm or "year" in key_norm:
                raw_season_values.append({"index": index, "field": str(key), "value": diagnostic_value(value)})
            if "club" in key_norm or "team" in key_norm:
                raw_club_values.append({"index": index, "field": str(key), "value": diagnostic_value(value)})
            if "competition" in key_norm or "league" in key_norm or "tournament" in key_norm:
                raw_competition_values.append({"index": index, "field": str(key), "value": diagnostic_value(value)})

    season_rows = []
    for row in raw_rows:
        if not isinstance(row, dict):
            continue
        raw_season = row.get("seasonId", row.get("season"))
        row_season = str(raw_season or "").strip()
        if row_season not in {season, short_season, season_start_year}:
            continue
        season_rows.append({
            "season": row_season,
            "club_id": _tm_club_id(row.get("clubId", row.get("club"))),
            "competition_id": str(row.get("competitionId") or ""),
            "appearances": _tm_scalar(row.get("appearances")),
            "goals": _tm_scalar(row.get("goals")),
            "assists": _tm_scalar(row.get("assists")),
            "yellow_cards": _tm_scalar(row.get("yellowCards")),
            "second_yellow_cards": _tm_scalar(row.get("secondYellowCards")),
            "red_cards": _tm_scalar(row.get("redCards")),
        })

    ids = sorted({r["club_id"] for r in season_rows if r["club_id"]})
    selected_id = str(club_id) if club_id is not None else None
    match_mode = "profile_club_id"
    matched = [r for r in season_rows if selected_id and r["club_id"] == selected_id]

    # If profile data does not resolve the club, use a unique club ID in the
    # requested season only. Never combine statistics from multiple clubs.
    if not matched and len(ids) == 1:
        selected_id = ids[0]
        matched = [r for r in season_rows if r["club_id"] == selected_id]
        match_mode = "unique_season_club_id"

    if not matched:
        return {
            "transfermarkt_goals": None,
            "transfermarkt_assists": None,
            "transfermarkt_appearances": None,
            "transfermarkt_yellow_cards": None,
            "transfermarkt_second_yellow_cards": None,
            "transfermarkt_red_cards": None,
            "transfermarkt_source": "Transfermarkt REST API – Zuordnung offen",
            "transfermarkt_source_url": "https://transfermarkt-api.fly.dev/docs",
            "transfermarkt_status": "club_match_unresolved",
            "transfermarkt_season": season,
            "transfermarkt_club": club,
            "transfermarkt_club_id": str(club_id) if club_id is not None else None,
            "transfermarkt_match_mode": "unresolved",
            "transfermarkt_rows_used": [],
            "transfermarkt_rows_found": len(raw_rows),
            "transfermarkt_season_rows": season_rows,
            "transfermarkt_season_club_ids": ids,
            "transfermarkt_api_rows_diagnostic": api_rows_diagnostic,
            "transfermarkt_raw_season_values": raw_season_values,
            "transfermarkt_raw_club_values": raw_club_values,
            "transfermarkt_raw_competition_values": raw_competition_values,
            "transfermarkt_direct_error": (
                f"Keine eindeutige Vereinszuordnung für {short_season}; "
                f"Profil-ID={club_id or 'unbekannt'}, Saison-IDs={ids}"
            ),
        }

    # A competition row is unique by season + club + competition. Do not
    # accidentally collapse distinct competitions or add duplicate rows.
    deduplicated = {}
    for row in matched:
        key = (row["season"], row["club_id"], row["competition_id"])
        deduplicated[key] = row
    rows = list(deduplicated.values())

    def total(field):
        vals = [r[field] for r in rows if r[field] is not None]
        return sum(vals) if vals else None

    return {
        "transfermarkt_goals": total("goals"),
        "transfermarkt_assists": total("assists"),
        "transfermarkt_appearances": total("appearances"),
        "transfermarkt_yellow_cards": total("yellow_cards"),
        "transfermarkt_second_yellow_cards": total("second_yellow_cards"),
        "transfermarkt_red_cards": total("red_cards"),
        "transfermarkt_source": "Transfermarkt REST API",
        "transfermarkt_source_url": "https://transfermarkt-api.fly.dev/docs",
        "transfermarkt_status": "ok_competition_sum",
        "transfermarkt_season": season,
        "transfermarkt_season_id": season_start_year,
        "transfermarkt_club": club,
        "transfermarkt_club_id": selected_id,
        "transfermarkt_match_mode": match_mode,
        "transfermarkt_rows_used": rows,
        "transfermarkt_rows_found": len(raw_rows),
        "transfermarkt_season_rows": season_rows,
        "transfermarkt_season_club_ids": ids,
        "transfermarkt_api_rows_diagnostic": api_rows_diagnostic,
        "transfermarkt_raw_season_values": raw_season_values,
        "transfermarkt_raw_club_values": raw_club_values,
        "transfermarkt_raw_competition_values": raw_competition_values,
    }


class FootballPlayerCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, url, interval, pause_rwe=DEFAULT_PAUSE_RWE, source_dfb=True, source_transfermarkt=True, source_fupa=True):
        self.session = async_get_clientsession(hass)
        self.rwe_url = url
        self.pause_rwe = pause_rwe
        self.source_dfb = source_dfb
        self.source_transfermarkt = source_transfermarkt
        self.source_fupa = source_fupa
        super().__init__(hass, _LOGGER, name="Football Player - Elias Huth", update_interval=interval)

    async def _get_text(self, url):
        # Use the normal Home Assistant HTTP client without browser impersonation.
        async with self.session.get(url, timeout=25) as response:
            response.raise_for_status()
            return await response.text()

    async def _get_transfermarkt_stats(self):
        """Fetch Transfermarkt's documented REST endpoints directly."""
        checked_at = datetime.now(ZoneInfo("Europe/Berlin")).isoformat()
        base = "https://transfermarkt-api.fly.dev"
        timeout = __import__("aiohttp").ClientTimeout(total=25)
        async def get_json(path):
            async with self.session.get(f"{base}{path}", timeout=timeout) as response:
                response.raise_for_status()
                return await response.json(content_type=None)

        try:
            # The hosted service allows only two requests per three seconds/IP.
            # Fetch profile first to resolve the current club, then stats.
            profile = await get_json(f"/players/{TRANSFERMARKT_PLAYER_ID}/profile")
            club_id = _tm_find_club_id(profile)
            await __import__("asyncio").sleep(1.6)
            payload = await get_json(f"/players/{TRANSFERMARKT_PLAYER_ID}/stats")
            dumped = _tm_dump(payload)
            payload_keys = sorted(dumped.keys()) if isinstance(dumped, dict) else []
            stats_rows = dumped.get("stats", []) if isinstance(dumped, dict) else []
            parsed = parse_transfermarkt_api_stats(
                payload, season=SEASON, club=CLUB_NAME, club_id=club_id
            )
            parsed.update({
                "transfermarkt_checked_at": checked_at,
                "transfermarkt_api_response_keys": payload_keys,
                "transfermarkt_error": None,
                "transfermarkt_direct_error": None,
                "transfermarkt_profile_club_id": club_id,
                "transfermarkt_api_stats_row_count": len(stats_rows) if isinstance(stats_rows, list) else None,
            })
            return parsed
        except Exception as err:
            _LOGGER.exception("Transfermarkt-REST-API-Abruf/Parsing fehlgeschlagen")
            # Preserve response diagnostics where possible instead of losing
            # all information when club matching fails.
            raise RuntimeError(f"{type(err).__name__}: {err}") from err

    async def _async_update_data(self):
        if self.pause_rwe:
            return await self._async_update_without_rwe()
        return await self._async_update_with_rwe()

    async def _async_update_without_rwe(self):
        """Use independent goal/assist sources while retaining legacy non-scoring data."""
        now = datetime.now(ZoneInfo("Europe/Berlin")).isoformat()
        result = {
            "goals": None, "appearances": None, "minutes": None,
            "yellow_cards": None, "yellow_red_cards": None, "red_cards": None,
            "rwe_assists": None, "rwe_status": "scoring_source_excluded",
            "career_records": [], "career_clubs": CAREER_CLUBS,
            "career_status": "not_requested", "career_source": "",
            "market_value_history": [], "market_value_status": "unavailable",
        }

        # RWE is deliberately NOT used for goals or assists. Its season page is
        # still used for appearances/minutes/cards, which have no equivalent
        # all-competition source in the currently configured providers.
        rwe_base = {}
        try:
            rwe_html = await self._get_text(self.rwe_url)
            rwe_base = parse_rwe_season(rwe_html)
            result.update({k: rwe_base.get(k) for k in
                           ("appearances", "minutes", "yellow_cards", "yellow_red_cards", "red_cards")})
            result.update({"rwe_status": "ok_non_scoring_stats", "rwe_checked_at": now})
        except Exception as rwe_err:
            result.update({"rwe_status": "unavailable", "rwe_error": str(rwe_err)})

        # Keep the dated market-value graph independent of the Transfermarkt API.
        try:
            market_html = await self._get_text(RWE_PROFILE_URL)
            history = parse_market_value_history(market_html, "Transfermarkt-Marktwertverlauf")
            if history:
                latest = history[-1]
                result.update({
                    "market_value": latest["value"],
                    "market_value_display": f"{latest['value'] // 1000} Tsd. €",
                    "market_value_source": latest.get("source", "Transfermarkt-Marktwertverlauf"),
                    "market_value_checked_at": now,
                    "market_value_history": history,
                    "market_value_status": "ok",
                })
            else:
                parsed_market = parse_market_value(market_html, "Transfermarkt-Marktwertverlauf")
                result.update(parsed_market)
                result["market_value_status"] = "ok" if parsed_market.get("market_value") is not None else "no_value_found"
        except Exception as market_err:
            result["market_value_error"] = str(market_err)

        provider_values, provider_errors = {}, {}
        fupa_data = {"fupa_status": "disabled", "fupa_source": "FuPa", "fupa_source_url": FUPA_PLAYER_URL}
        if self.source_fupa:
            fupa_data["fupa_status"] = "unavailable"
            try:
                fupa_html = await self._get_text(FUPA_PLAYER_URL)
                fupa_data = parse_fupa_season(fupa_html)
            except Exception as fupa_err:
                fupa_data["fupa_error"] = str(fupa_err)
        for key, url in (("sportde", SPORTDE_ASSISTS_URL), ("fussballeuropa", FUSSBALLEUROPA_ASSISTS_URL)):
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

        tm_data = {"transfermarkt_status": "disabled", "transfermarkt_source": "Transfermarkt",
                   "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL}
        if self.source_transfermarkt:
            try:
                tm_data = await self._get_transfermarkt_stats()
            except Exception as tm_err:
                # A temporary API outage must not erase values from other providers.
                tm_data = {"transfermarkt_status": "error", "transfermarkt_error": str(tm_err),
                           "transfermarkt_source": "Transfermarkt – derzeit nicht erreichbar",
                           "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL}

        def highest(values):
            valid = {name: value for name, value in values.items() if isinstance(value, (int, float))}
            return (max(valid.values()) if valid else None), valid

        goal_value, goal_values = highest({"Transfermarkt": tm_data.get("transfermarkt_goals"),
                                           "FuPa (Liga)": fupa_data.get("fupa_goals")})
        assist_value, assist_values = highest({"Transfermarkt": tm_data.get("transfermarkt_assists"),
                                               "Sport.de": provider_values.get("sportde"),
                                               "Fussballeuropa": provider_values.get("fussballeuropa"),
                                               "FuPa (Liga)": fupa_data.get("fupa_assists")})

        # RWE supplies the all-competition appearance total; DFB/FuPa are
        # retained as separate league-only checks, never added to it.
        result.update(dfb_data)
        result.update(tm_data)
        result.update(fupa_data)
        result.update({
            "goals": goal_value, "goals_source_values": goal_values,
            "assists": assist_value, "assist_source_values": assist_values,
            "assists_is_minimum": False,
            "assists_coverage": "Höchster belegter Quellenwert; keine Addition.",
            "primary_source": max(goal_values, key=goal_values.get) if goal_values else "Keine Quelle verfügbar",
            "assist_sources": list(assist_values),
            "assist_source_errors": {**provider_errors, **({"fupa": fupa_data.get("fupa_error")} if fupa_data.get("fupa_error") else {})},
            "scorer_points_minimum": goal_value + assist_value if goal_value is not None and assist_value is not None else None,
            "season": SEASON,
            "scope": "RWE nur für Einsätze/Minuten/Karten; Tore und Assists = höchster belegter Wert aus Transfermarkt/FuPa/Assistquellen. Keine Addition.",
            "rwe_paused": False,
            "last_updated": now,
        })

        # Preserve last successful values during temporary upstream outages.
        previous = self.data or {}
        for key in ("appearances", "minutes", "market_value", "market_value_display",
                    "market_value_source", "market_value_checked_at", "market_value_history"):
            if result.get(key) in (None, [], "") and previous.get(key) not in (None, [], ""):
                result[key] = previous[key]
                result[f"{key}_retained"] = True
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
            fupa_data = {"fupa_status": "disabled", "fupa_source": "FuPa", "fupa_source_url": FUPA_PLAYER_URL}
            if self.source_fupa:
                fupa_data["fupa_status"] = "unavailable"
                try:
                    fupa_html = await self._get_text(FUPA_PLAYER_URL)
                    fupa_data = parse_fupa_season(fupa_html)
                except Exception as fupa_err:
                    fupa_data["fupa_error"] = str(fupa_err)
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
            market_profile_html = None
            tm_data_market = {"market_value_history": []}
            try:
                # The RWE player profile mirrors Transfermarkt's current market value
                # and dated value history. The career subpage does not reliably expose it.
                market_profile_html = await self._get_text(RWE_PROFILE_URL)
                market_history = parse_market_value_history(
                    market_profile_html, "RWE-Portal / Transfermarkt-Marktwertverlauf"
                )
                if market_history:
                    latest_market = market_history[-1]
                    tm_data_market = {
                        "market_value": latest_market["value"],
                        "market_value_display": f"{latest_market['value'] // 1000} Tsd. €",
                        "market_value_source": latest_market["source"],
                        "market_value_checked_at": datetime.now(ZoneInfo("Europe/Berlin")).isoformat(),
                        "market_value_history": market_history,
                    }
                else:
                    tm_data_market = parse_market_value(
                        market_profile_html, "RWE-Portal / Transfermarkt-Marktwertverlauf"
                    )
                    tm_data_market["market_value_history"] = []
            except Exception as history_err:
                tm_data_market = {
                    "market_value_history": [],
                    "market_value_error": str(history_err),
                }
                _LOGGER.warning("Marktwertprofil/-historie konnte nicht geladen werden: %s", history_err)

            # Transfermarkt profile: try the requested page first. Transfermarkt
            # may block automated requests; in that case use the RWE career table,
            # which mirrors Transfermarkt season totals, and mark the fallback.
            tm_data = {"transfermarkt_status": "disabled", "transfermarkt_source": "Transfermarkt", "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL}
            if self.source_transfermarkt:
                tm_data = {}
                try:
                    tm_data = await self._get_transfermarkt_stats()
                    # Keep market value retrieval isolated from the stats API.
                    try:
                        tm_html = await self._get_text(TRANSFERMARKT_PROFILE_URL)
                        tm_data.update(parse_market_value(tm_html, "Transfermarkt"))
                    except Exception as market_err:
                        tm_data["market_value_error"] = str(market_err)
                except Exception as tm_err:
                    try:
                        career_html = await self._get_text(RWE_CAREER_URL)
                        tm_data = parse_rwe_career_season(career_html)
                        # This is a RWE mirror of Transfermarkt career totals,
                        # not a successful read of the Transfermarkt profile.
                        tm_data["rwe_mirror_goals"] = tm_data.pop("transfermarkt_goals", None)
                        tm_data["rwe_mirror_assists"] = tm_data.pop("transfermarkt_assists", None)
                        tm_data["rwe_mirror_appearances"] = tm_data.pop("transfermarkt_appearances", None)
                        tm_data["transfermarkt_status"] = "rwe_mirror_fallback"
                        tm_data["transfermarkt_source"] = "RWE-Karrieretabelle (Spiegelwerte)"
                        tm_data["transfermarkt_source_url"] = RWE_CAREER_URL
                        tm_data["transfermarkt_direct_error"] = f"{type(tm_err).__name__}: {tm_err}"
                        tm_data["transfermarkt_error"] = f"{type(tm_err).__name__}: {tm_err}"
                        tm_data["transfermarkt_checked_at"] = datetime.now(ZoneInfo("Europe/Berlin")).isoformat()
                        tm_data["transfermarkt_sdk_version"] = "5.0.0"
                        tm_data["transfermarkt_api_response_keys"] = []
                        try:
                            tm_data.update(parse_market_value(career_html, "RWE-Portal"))
                        except Exception as market_err:
                            tm_data["market_value_error"] = str(market_err)
                    except Exception as mirror_err:
                        tm_data = {
                            "transfermarkt_status": "error",
                            "transfermarkt_error": f"{type(tm_err).__name__}: {tm_err}",
                            "transfermarkt_direct_error": f"{type(tm_err).__name__}: {tm_err}",
                            "transfermarkt_fallback_error": f"{type(mirror_err).__name__}: {mirror_err}",
                            "transfermarkt_checked_at": datetime.now(ZoneInfo("Europe/Berlin")).isoformat(),
                            "transfermarkt_sdk_version": "5.0.0",
                            "transfermarkt_api_response_keys": [],
                            "transfermarkt_source": "Transfermarkt – Abruf fehlgeschlagen",
                            "transfermarkt_source_url": TRANSFERMARKT_PROFILE_URL,
                        }

            # Prefer the RWE player profile's mirrored Transfermarkt value/history
            # if Transfermarkt blocks automated profile requests or changes its markup.
            if tm_data_market.get("market_value") is not None:
                for market_key in (
                    "market_value", "market_value_display", "market_value_source",
                    "market_value_checked_at", "market_value_history",
                ):
                    tm_data[market_key] = tm_data_market.get(market_key)
            elif tm_data_market.get("market_value_error"):
                tm_data.setdefault("market_value_error", tm_data_market["market_value_error"])

            # The direct Transfermarkt REST API is the canonical all-competitions
            # source when its season/club aggregation succeeded. Keep the RWE
            # season row separate as an independent cross-check; never blend
            # values from different providers into one total.
            tm_ok = tm_data.get("transfermarkt_status") in (
                "ok_total_row", "ok_season_row", "ok_competition_sum"
            )
            rwe_goals = base.get("goals")
            rwe_assists = base.get("rwe_assists")
            goal_source_values = {name: value for name, value in {
                "Transfermarkt": tm_data.get("transfermarkt_goals") if tm_ok else None,
                "FuPa (Liga)": fupa_data.get("fupa_goals"),
            }.items() if value is not None}
            primary_goals = max(goal_source_values.values()) if goal_source_values else None
            primary_goal_source = max(goal_source_values, key=goal_source_values.get) if goal_source_values else "Keine Quelle verfügbar"

            assist_source_values = {name: value for name, value in {
                "Transfermarkt": tm_data.get("transfermarkt_assists") if tm_ok else None,
                "Sport.de": provider_values.get("sportde"),
                "Fussballeuropa": provider_values.get("fussballeuropa"),
                "FuPa (Liga)": fupa_data.get("fupa_assists"),
            }.items() if value is not None}
            primary_assists = max(assist_source_values.values()) if assist_source_values else None
            primary_assists_is_minimum = True
            primary_assists_coverage = (
                "Höchster verifizierter Quellenwert; Quellen können unterschiedliche Wettbewerbsumfänge haben. "
                "Liga- und Pokalwerte werden nicht addiert."
            )
            confirmed_assist_sources = [name for name, value in assist_source_values.items() if value > 0]

            return {
                **base,
                **dfb_data,
                **career_data,
                **tm_data,
                **fupa_data,
                "rwe_goals": rwe_goals,
                "rwe_assists": rwe_assists,
                "goals": primary_goals,
                "assists": primary_assists,
                "primary_source": primary_goal_source,
                "goals_source_values": goal_source_values,
                "assist_source_values": assist_source_values,
                "assists_is_minimum": primary_assists_is_minimum,
                "assists_coverage": primary_assists_coverage,
                "assist_sources": confirmed_assist_sources,
                "transfermarkt_assists": tm_data.get("transfermarkt_assists"),
                "transfermarkt_status": tm_data.get("transfermarkt_status"),
                "transfermarkt_source": tm_data.get("transfermarkt_source"),
                "transfermarkt_error": tm_data.get("transfermarkt_error"),
                "transfermarkt_direct_error": tm_data.get("transfermarkt_direct_error"),
                "assist_source_errors": {**provider_errors, **({"fupa": fupa_data.get("fupa_error")} if fupa_data.get("fupa_error") else {})},
                "goals_source_errors": {"fupa": fupa_data.get("fupa_error")} if fupa_data.get("fupa_error") else {},
                "scorer_points_minimum": primary_goals + primary_assists
                    if primary_goals is not None and primary_assists is not None else None,
                "season": SEASON,
                "scope": "Höchster belegter Quellenwert; Pflichtspiele Liga/Pokal, FuPa-Zeile Liga-only. Keine Addition unterschiedlicher Quellen.",
                "last_updated": datetime.now(ZoneInfo("Europe/Berlin")).isoformat(),
            }
        except Exception as err:
            raise UpdateFailed(f"Spielerstatistik konnte nicht aktualisiert werden: {err}") from err
