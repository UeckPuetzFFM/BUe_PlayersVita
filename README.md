# Football Player Glass Card

Custom Lovelace card for Home Assistant showing a football player's profile and performance statistics.

## Version

**2.0.1**

### Changes in 2.0.1
- Missing entities are displayed as `–`.
- `unknown` and `unavailable` states are displayed as `–`.
- A real numeric value of `0` remains visible as `0`.
- Missing market values are displayed as `–`.
- Statistic values are clipped to prevent long text from overflowing their tiles.

## Installation with HACS

1. Open **HACS → Frontend**.
2. Open the three-dot menu and select **Custom repositories**.
3. Enter your GitHub repository URL.
4. Select category **Dashboard**.
5. Add the repository and install **Football Player Glass Card**.
6. Add the Lovelace resource if HACS does not add it automatically:
   - URL: `/hacsfiles/football-player-glass-card/football-player-glass-card.js`
   - Resource type: **JavaScript Module**
7. Refresh the browser cache.

## Manual installation

1. Copy `football-player-glass-card.js` to `/config/www/`.
2. Add this Lovelace resource:
   - URL: `/local/football-player-glass-card.js`
   - Resource type: **JavaScript Module**
3. Refresh the browser cache.

## Example Lovelace configuration

```yaml
type: custom:football-player-glass-card
name: Elias Huth
club: Sportfreunde Siegen
competition: Alle Saisonspiele
season: 2026/27

goals_entity: sensor.football_player_tore_alle_spiele
assists_entity: sensor.football_player_assists_mindestens
scorer_entity: sensor.football_player_scorerpunkte_mindestens
matches_entity: sensor.football_player_einsatze_alle_spiele
minutes_entity: sensor.football_player_spielminuten_alle_spiele
yellow_cards_entity: sensor.football_player_gelbe_karten_alle_spiele
yellow_red_cards_entity: sensor.football_player_gelb_rote_karten_alle_spiele
red_cards_entity: sensor.football_player_rote_karten_alle_spiele
market_value_entity: sensor.marktwert

show_goals: true
show_assists: true
show_matches: true
show_scorer: true
show_yellow_cards: true
show_yellow_red_cards: true
show_red_cards: true
show_minutes: true
show_market_value: true
show_mvp_score: true
```

Set `mvp_entity` to the entity ID of an MVP score sensor if one is available.

## Important

This repository contains the **Lovelace frontend card only**. It does not contain the separate `football_player` Home Assistant integration or its Python backend. The card expects the configured Home Assistant entities to exist.

The JavaScript file passed a Node.js syntax check. Runtime behavior has not yet been tested in a live Home Assistant instance.
