# Football Player Glass Card 1.3.0

Liquid-Glass Lovelace Card für Elias Huth (Sportfreunde Siegen), Saison 2026/27.
Die Zählweise umfasst Liga, Pokal, Freundschafts- und Testspiele.

## Voraussetzung
Installiere zuerst die Integration:
https://github.com/YOUR_GITHUB_USERNAME/ha-football-player-stats

## HACS-Installation
1. HACS → Frontend/Dashboards → ⋮ → Benutzerdefinierte Repositories.
2. Repository-URL eintragen, Kategorie **Dashboard** wählen.
3. Installieren und Browser/App neu laden.
4. Dashboard bearbeiten → Karte hinzufügen → Manuell.

## YAML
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
minutes_entity: sensor.football_player_spielminuten_alle_spiele\nyellow_cards_entity: sensor.football_player_gelbe_karten_alle_spiele\nred_cards_entity: sensor.football_player_rote_karten_alle_spiele
photo: /local/players/elias-huth.jpg
```
Passe Entity-IDs an, falls Home Assistant Suffixe vergeben hat.

## Spielerfoto
Lege ein rechtmäßig verwendbares Spielerfoto unter folgendem Pfad ab:

`/config/www/players/elias-huth.jpg`

Der Pfad in der Card lautet dann `photo: /local/players/elias-huth.jpg`.
Den Ordner `players` bei Bedarf unter `www` anlegen. Ohne Foto zeigt die Card
ein neutrales Fußball-Symbol. Das Foto wird links angezeigt; Name, Verein und
die vier Leistungswerte stehen kompakt rechts daneben.

## Assists
Die Karte kennzeichnet Assists als Mindestwert, solange keine vollständige
und unabhängige Statistik über Liga, Pokal und Testspiele verfügbar ist.
Daten unterschiedlicher Quellen werden nicht addiert, da sie sich überschneiden.

MIT License.


## Mitgeliefertes Spielerfoto

Das Spielerfoto ist im Paket unter `www/players/elias-huth.jpg` enthalten. Kopiere diesen Ordner nach `/config/www/players/` in Home Assistant. In der Card ist `photo: /local/players/elias-huth.jpg` einzutragen.


## Version 1.3.0 – Stabilität

Die Card baut ihr HTML nur einmal auf und aktualisiert danach ausschließlich die Werte. Dadurch wird das Foto nicht bei jedem Home-Assistant-Update neu geladen. Nicht vorhandene Sensor-Entitäten werden im Statusbereich mit ihrer Entity-ID angezeigt.
\n\n## Kartenstatistik\nDie Card zeigt zusätzlich gelbe und rote Karten. Die Sensoren werden von Version 1.2.0 der Football Player Stats-Integration bereitgestellt.\n