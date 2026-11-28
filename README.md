# Football Player Glass Card 1.6.0

Liquid-Glass-Spielerkarte mit Vereins- und Saisonauswahl sowie wechselndem Spielerfoto je Verein.

## Vereinsfotos

Die Karte kann für jeden Vereinsnamen ein eigenes echtes Spielerfoto anzeigen. Lege die Fotos in Home Assistant unter `/config/www/players/` ab und ergänze die Konfiguration beispielsweise so:

```yaml
photo: /local/players/elias-huth.jpg
club_photos:
  Sportfreunde Siegen: /local/players/elias-huth-siegen.jpg
  Vitesse Arnheim: /local/players/elias-huth-vitesse.jpg
  SSV Jahn Regensburg: /local/players/elias-huth-regensburg.jpg
  FSV Zwickau: /local/players/elias-huth-zwickau.jpg
  FC Rot-Weiß Erfurt: /local/players/elias-huth-erfurt.jpg
  Hannover 96 U19: /local/players/elias-huth-hannover-u19.jpg
  Hannover 96 II: /local/players/elias-huth-hannover-ii.jpg
  1. FC Kaiserslautern: /local/players/elias-huth-kaiserslautern.jpg
  Hallescher FC: /local/players/elias-huth-halle.jpg
  Erzgebirge Aue: /local/players/elias-huth-aue.jpg
```

Die Schlüssel müssen exakt den Vereinsnamen aus `career_clubs` entsprechen. Für Vereine ohne eigenes Foto wird `photo` als Fallback verwendet. Wenn auch dieses fehlt, erscheint ein Fußball-Platzhalter. Die Karte erzeugt keine künstlichen Trikots und lädt keine Fotos ohne explizite Konfiguration nach.

## Installation

1. `football-player-glass-card.js` in den bestehenden Lovelace-Ressourcenordner kopieren und überschreiben.
2. Browser-Cache leeren bzw. Dashboard neu laden.
3. `club_photos` in der Kartenkonfiguration ergänzen.

Die Datenintegration bleibt unverändert. Die Vereins-/Saisonauswahl liest die Karriereattribute der konfigurierten Statistik-Entität.


## Originaltrikot-Fotos

Die Card wechselt das Spielerfoto automatisch für Vereine, für die eine konkrete Bildquelle hinterlegt ist:

- Sportfreunde Siegen: offizieller Vereins-Beitragsbild-Link zum Wechsel von Elias Huth (21.07.2026): https://www.sportfreunde-siegen.de/artikel/109516/schur-elias-huth
- Vitesse Arnheim: redaktionelles Archivfoto von Elias Huth im Vitesse-Trikot bei De Gelderlander: https://www.gelderlander.nl/vitesse/wie-moet-er-in-de-spits-bij-vitesse-stem-mee-in-onze-poll-basiself-ongewijzigd~a976c01f/

Für andere Vereine ist in dieser Ausgabe noch kein ausreichend verifizierter, direkt einbindbarer Bildlink hinterlegt. In diesem Fall verwendet die Card das allgemeine Spielerfoto aus `photo`. Die Bilddateien werden nicht in diesem ZIP gespiegelt; die Card lädt die beiden Bilder direkt von ihren Publishern. Bitte beachte deren Nutzungs- und Hotlink-Regeln.


## Version 1.7.0 – Konfigurationsdialog

Die Karte besitzt jetzt einen Home-Assistant-Konfigurationseditor. Im visuellen Editor
können Spielername, Standardverein, Foto, Saison, Sensor-Entitäten und die Sichtbarkeit
der einzelnen Kennzahlen eingestellt werden. Tore, Vorlagen, Einsätze, Scorerpunkte,
Gelbe Karten, Gelb-Rote Karten, Rote Karten und Spielminuten lassen sich unabhängig
ein- und ausblenden. Die YAML-Konfiguration bleibt weiterhin unterstützt.

Nach dem Ersetzen der JS-Datei den Browser-Cache aktualisieren. Die Integration
muss für diese reine Frontend-Erweiterung nicht aktualisiert werden.


### Version 1.7.1
Fehlende oder nicht verfügbare Statistikwerte werden in den Zahlenfeldern als Gedankenstrich (–) angezeigt, nicht als leerer Wert oder „Keine Daten“. Ein fehlender Wert wird weiterhin nicht mit 0 gleichgesetzt.


### Version 1.7.2
- Fehlerbehebung: Vereins- und Saison-Dropdowns behalten ihre Bedienbarkeit; unveränderte Auswahlwerte werden bei Home-Assistant-Updates nicht erneut gesetzt.


## Version 1.8.0 – Marktwert
Der aktuelle Marktwert kann über `market_value_entity` eingebunden und im visuellen Editor mit `show_market_value` ein- oder ausgeblendet werden. Standard-Entität: `sensor.football_player_marktwert` (wird von Version 1.6.0 der Football Player Stats-Integration bereitgestellt).


## Version 1.8.1 – Marktwertverlauf
- Die Marktwertanzeige ist anklickbar.
- Ein Klick oeffnet den Home-Assistant-Mehr-Info-Dialog der konfigurierten Marktwert-Entitaet.
- Dort kann Home Assistant den gespeicherten Verlauf anzeigen, sofern der Sensor numerische EUR-Werte liefert und Recorder-Verlaufsdaten vorhanden sind.


## Version 1.8.2
- Marktwert-Entitaet standardmaessig auf `sensor.marktwert` gesetzt.
- Numerische EUR-Zustaende werden fuer die Anzeige deutsch formatiert.


## Version 1.9.0 – Fünfjahres-Marktwertgraph
- Klick auf den Marktwert öffnet ein Liquid-Glass-Dialogfenster in der Karte.
- Ruft die letzten fünf Jahre aus der Home-Assistant-Historie ab.
- Zeigt je Monat den letzten tatsächlich gespeicherten Wert.
- Fehlende historische Daten werden nicht erfunden oder interpoliert.
- Für einen aussagekräftigen Verlauf müssen numerische EUR-Werte im Recorder gespeichert sein.


## Version 1.9.1 – Marktwertformat
- Werte ab 1.000 EUR werden kompakt als `300K €` angezeigt.
- Werte ab 1.000.000 EUR werden als `1,5 Mio. €` angezeigt.
- Der Sensorzustand bleibt numerisch, damit die Langzeitstatistik weiterhin funktioniert.


Version 1.9.2: Market-value modal prefers dated market_value_history supplied by the integration, groups observations monthly, and falls back to Home Assistant recorder history.


## Version 1.9.3 – lokale Vereinsfotos
Die Card verwendet die vom Anwender angegebenen lokalen `/local/players/...`-Pfade für die Vereinsauswahl. Die Bilddateien müssen unter `/config/www/players/` liegen. Für Vereine ohne zugeordnetes Bild wird weiterhin das konfigurierte Standardfoto bzw. der Platzhalter angezeigt.


## MVP Score (optional)

Der MVP Score wird als kreisförmiger Ring mit Wert von 0 bis 100 angezeigt. Die Karte berechnet den Score **nicht selbst** und erfindet keine Werte. Weise im visuellen Editor eine Sensor-Entität zu, die den originalen MVP-Wert liefert (z. B. aus einer eigenen Integration oder einem Template-Sensor).

Beispiel:

```yaml
mvp_entity: sensor.elias_huth_mvp_score
show_mvp_score: true
```

Der Sensorzustand muss eine Zahl zwischen 0 und 100 enthalten. Optionale Attribute `source`, `updated_at` oder `last_updated` werden als Quellen-/Standhinweis angezeigt. Ohne konfigurierte oder verfügbare MVP-Entität bleibt der MVP-Bereich ausgeblendet.
