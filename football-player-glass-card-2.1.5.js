/* Football Player Glass Card 2.1.5 – Marktwerthistorie aus Transfermarkt API */
class FootballPlayerGlassCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("football-player-glass-card-editor");
  }
  static getStubConfig() {
    return {
      name: "Elias Huth",
      club: "Sportfreunde Siegen",
      goals_entity: "sensor.tore_alle_spiele",
      assists_entity: "sensor.assists_mindestens",
      show_goals: true,
      show_assists: true,
      show_matches: true,
      show_scorer: true,
      show_yellow_cards: true,
      show_yellow_red_cards: true,
      show_red_cards: true,
      show_minutes: true,
      market_value_entity: "sensor.marktwert",
      show_market_value: true,
      mvp_entity: "",
      show_mvp_score: true
    };
  }
  setConfig(config) {
    if (!config.goals_entity || !config.assists_entity) {
      throw new Error("Bitte goals_entity und assists_entity konfigurieren.");
    }
    this.config = {
      name: "Elias Huth", club: "Sportfreunde Siegen",
      competition: "Alle Saisonspiele", season: "2026/27",
      goals_entity: "sensor.tore_alle_spiele",
      assists_entity: "sensor.assists_mindestens",
      scorer_entity: "sensor.scorerpunkte_mindestens",
      matches_entity: "sensor.einsatze_alle_spiele",
      minutes_entity: "sensor.spielminuten_alle_spiele",
      yellow_cards_entity: "sensor.gelbe_karten_alle_spiele",
      red_cards_entity: "sensor.rote_karten_alle_spiele",
      yellow_red_cards_entity: "sensor.gelb_rote_karten_alle_spiele",
      stats_entity: config.goals_entity,
      show_goals: true,
      show_assists: true,
      show_matches: true,
      show_scorer: true,
      show_yellow_cards: true,
      show_yellow_red_cards: true,
      show_red_cards: true,
      show_minutes: true,
      market_value_entity: "sensor.marktwert",
      show_market_value: true,
      mvp_entity: "",
      show_mvp_score: true,
      photo: "",
      // Lokale Originalfotos aus /config/www/players/ (im Frontend unter /local/players/ erreichbar).
      club_photos: {
        "Sportfreunde Siegen": "/local/players/Siegen.jpg",
        "Vitesse Arnheim": "/local/players/Vitesse.jpeg",
        "SSV Jahn Regensburg": "/local/players/Regensburg.jpeg",
        "FSV Zwickau": "/local/players/Zwickau.jpeg",
        "FC Rot-Weiß Erfurt": "/local/players/Erfurt.jpeg",
        "Hannover 96 U19": "/local/players/Hannover.jpg",
        "Hannover 96 II": "/local/players/Hannover.jpeg",
        "1. FC Kaiserslautern": "/local/players/Kaiserslautern.jpeg",
        "1. FC Kaiserslautern II": "/local/players/Kaiserslautern.jpeg",
        "Hallescher FC": "/local/players/Halle.jpeg",
        "FC Erzgebirge Aue": "/local/players/Aue.jpeg"
      }, ...config,
    };
    this._built = false;
  }
  set hass(hass) {
    this._hass = hass;
    if (!this._built) this._build();
    this._updateValues();
  }
  getCardSize() { return 3; }
  _safe(v) {
    return String(v ?? "").replace(/[&<>"']/g, c => ({
      "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
    })[c]);
  }
  _entityValue(id) {
    const entity = this._hass?.states?.[id];
    if (!entity) return { value: "–", missing: true, attrs: {} };
    const state = String(entity.state ?? "").trim();
    // unknown/unavailable sind keine Messwerte. Echte numerische Nullen
    // bleiben dagegen gültige Werte und werden weiterhin als 0 angezeigt.
    if (!state || state === "unknown" || state === "unavailable" ||
        state === "Entität fehlt" || state === "Nicht verfügbar" ||
        state === "Lädt …") {
      return { value: "–", missing: true, attrs: entity.attributes || {} };
    }
    return { value: state, missing: false, attrs: entity.attributes || {} };
  }
  _build() {
    if (!this.config) return;
    const c = this.config;
    this.innerHTML = `
      <ha-card><style>
      .fp{padding:16px;border-radius:22px;color:var(--primary-text-color);
        background:radial-gradient(circle at 8% 0%,rgba(80,190,150,.22),transparent 42%),
        linear-gradient(135deg,rgba(255,255,255,.13),rgba(255,255,255,.035));
        border:1px solid rgba(255,255,255,.2);
        box-shadow:inset 0 1px 0 rgba(255,255,255,.22),0 8px 28px rgba(0,0,0,.12);
        backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
      .top{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:10px;letter-spacing:.8px;opacity:.76}
      .pill{padding:5px 9px;border-radius:20px;background:rgba(70,190,130,.16);color:var(--success-color,#40c98a);font-weight:700}
      .profile{display:flex;align-items:stretch;gap:14px;margin:14px 0 10px;min-width:0}
      .photo,.placeholder{width:112px;height:142px;flex:0 0 112px;object-fit:cover;object-position:center top;border-radius:16px;background:rgba(255,255,255,.1)}
      .placeholder{display:grid;place-items:center;font-size:38px}
      .portrait{width:112px;height:142px;flex:0 0 112px;overflow:hidden;border-radius:16px;background:rgba(255,255,255,.1)}
      .portrait .photo{display:block;width:100%;height:100%;object-fit:cover;object-position:center top}
      .portrait .placeholder{width:100%;height:100%}
      .details{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:9px}
      .name{font-size:21px;font-weight:760;line-height:1.12}.club{margin-top:4px;opacity:.72;font-size:12px}
      .stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 12px}
      .stat{min-width:0;padding:7px 8px;border-radius:12px;background:rgba(255,255,255,.075);border:1px solid rgba(255,255,255,.085)}
      .label{font-size:9px;line-height:1.25;letter-spacing:.45px;opacity:.7}
      .num{margin-top:3px;font-size:25px;line-height:1.05;font-weight:780;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
      .selectors{display:flex;gap:8px;margin:12px 0 2px;flex-wrap:wrap}
      .selectors select{min-width:0;flex:1;padding:8px 10px;border-radius:11px;color:var(--primary-text-color);background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.18);font:inherit;font-size:12px;}
      .mvp-wrap{display:flex;align-items:center;gap:14px;margin:12px 0 4px;padding:12px;border-radius:16px;background:linear-gradient(135deg,rgba(255,255,255,.10),rgba(255,255,255,.035));border:1px solid rgba(255,255,255,.12)}
      .mvp-wrap[hidden]{display:none!important}.mvp-ring{width:92px;height:92px;flex:0 0 92px;display:block;filter:drop-shadow(0 3px 8px rgba(30,170,75,.16))}
      .mvp-track{fill:none;stroke:rgba(127,140,150,.22);stroke-width:8}.mvp-progress{fill:none;stroke:#39b94d;stroke-width:8;stroke-linecap:round;transform:rotate(-90deg);transform-origin:50% 50%;transition:stroke-dashoffset .8s ease,stroke .5s ease}
      .mvp-number{font-size:27px;font-weight:780;fill:var(--primary-text-color);text-anchor:middle}.mvp-caption{font-size:11px;fill:var(--secondary-text-color);text-anchor:middle;letter-spacing:.4px}
      .mvp-copy{min-width:0;display:flex;flex-direction:column;gap:4px}.mvp-title{font-size:13px;font-weight:750}.mvp-description{font-size:11px;line-height:1.4;opacity:.72}.mvp-meta{font-size:10px;opacity:.5}
      .market-value{cursor:pointer;text-decoration:underline;text-decoration-style:dotted;text-underline-offset:3px}.market-value:focus-visible{outline:2px solid var(--primary-color);outline-offset:3px;border-radius:4px}
      .mv-overlay{position:fixed;inset:0;z-index:9999;background:rgba(0,0,0,.62);display:flex;align-items:center;justify-content:center;padding:16px;box-sizing:border-box}
      .mv-panel{width:min(720px,100%);max-height:88vh;overflow:auto;border-radius:24px;padding:20px;color:var(--primary-text-color);background:var(--card-background-color,rgba(35,35,35,.96));border:1px solid var(--divider-color,rgba(255,255,255,.2));box-shadow:0 20px 70px rgba(0,0,0,.4);backdrop-filter:blur(22px)}
      .mv-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}.mv-title{font-size:19px;font-weight:750}.mv-current{font-size:28px;font-weight:800;margin:8px 0 2px;font-variant-numeric:tabular-nums}.mv-sub{font-size:12px;opacity:.65}
      .mv-close{border:0;border-radius:50%;width:36px;height:36px;font-size:23px;color:inherit;background:rgba(127,127,127,.16);cursor:pointer}
      .mv-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:14px 0 4px}.mv-metric{min-width:0;padding:12px;border:1px solid var(--divider-color,rgba(255,255,255,.16));border-radius:14px;background:rgba(127,127,127,.09)}.mv-metric span{display:block;font-size:11px;opacity:.68;margin-bottom:5px}.mv-metric strong{font-size:16px;font-weight:800;font-variant-numeric:tabular-nums}.mv-chart{width:100%;height:auto;display:block;margin-top:18px;overflow:visible}.mv-empty{padding:24px 12px;text-align:center;opacity:.72;line-height:1.5}.mv-legend{font-size:11px;opacity:.6;margin-top:8px}@media(max-width:520px){.mv-metrics{grid-template-columns:1fr}.mv-metric{padding:9px}}
      .mv-axis{font-size:10px;fill:var(--secondary-text-color,#999)}
      .foot{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;font-size:11px;opacity:.72}
      .note{font-size:10px;line-height:1.4;opacity:.62;margin-top:8px}
      .source{font-size:10px;opacity:.48;margin-top:8px}.stat[hidden],[data-stat][hidden]{display:none!important}
      .manual-compare{margin-top:10px;padding:10px 12px;border:1px solid var(--divider-color,rgba(255,255,255,.16));border-radius:15px;background:rgba(127,127,127,.07);backdrop-filter:blur(12px)}
      .manual-compare[hidden]{display:none!important}.manual-compare-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px}.manual-compare-title{font-size:9px;letter-spacing:.11em;opacity:.58;font-weight:750}.manual-compare-toggle{border:1px solid var(--divider-color,rgba(255,255,255,.2));border-radius:999px;padding:4px 9px;background:rgba(127,127,127,.10);color:var(--primary-text-color);font:inherit;font-size:10px;font-weight:650;cursor:pointer;white-space:nowrap}.manual-compare-toggle:hover{background:rgba(127,127,127,.2)}.manual-compare-content[hidden]{display:none!important}
      .manual-compare-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}.manual-compare-grid>div{display:grid;grid-template-columns:1fr auto;gap:3px 8px;align-items:baseline}
      .manual-compare-grid span{font-size:11px;opacity:.72}.manual-compare-grid strong{font-size:17px;font-variant-numeric:tabular-nums}.manual-compare-grid small{font-size:10px;opacity:.62}.manual-compare-grid em{font-size:10px;font-style:normal;text-align:right;opacity:.8}
      .manual-compare-foot{font-size:9px;opacity:.52;margin-top:7px}
      .rwe-check{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:9px;padding-top:8px;border-top:1px solid var(--divider-color,rgba(255,255,255,.13))}
      .rwe-check>div{min-width:0;display:flex;justify-content:space-between;gap:5px;font-size:10px;opacity:.78}
      .rwe-check strong{font-variant-numeric:tabular-nums;white-space:nowrap}
      @media(max-width:360px){.fp{padding:12px}.profile{gap:9px}.portrait{width:88px;height:124px;flex-basis:88px}.portrait .photo,.portrait .placeholder{width:100%;height:100%}.name{font-size:18px}.num{font-size:22px}.stats{gap:6px}.stat{padding:6px}}
      </style><div class="fp">
        <div class="top"><span class="pill">${this._safe(c.competition)}</span><span data-value="season-label">SAISON ${this._safe(c.season)}</span></div>
        <div class="profile">
          <div class="portrait" data-value="portrait">
            ${c.photo ? `<img class="photo" data-value="player-photo" src="${this._safe(c.photo)}" alt="${this._safe(c.name)} im Vereinstrikot" loading="lazy">` : `<div class="placeholder" data-value="photo-placeholder" aria-label="Kein Spielerfoto hinterlegt">⚽</div>`}
          </div>
          <div class="details">
            <div><div class="name">${this._safe(c.name)}</div><div class="club">${this._safe(c.club)}</div></div>
            <div class="stats">
              <div class="stat" data-stat="goals"><div class="label">⚽ TORE</div><div class="num" data-value="goals">–</div></div>
              <div class="stat" data-stat="assists"><div class="label">🅰 VORLAGEN*</div><div class="num" data-value="assists">–</div></div>
              <div class="stat" data-stat="matches"><div class="label">EINSÄTZE</div><div class="num" data-value="matches">–</div></div>
              <div class="stat" data-stat="scorer"><div class="label">SCORERPUNKTE*</div><div class="num" data-value="scorer">–</div></div>
              <div class="stat" data-stat="elf_of_week_total"><div class="label">⭐ ELF DER WOCHE · KARRIERE</div><div class="num" data-value="elf_of_week_total">–</div></div>
              <div class="stat" data-stat="elf_of_week_season"><div class="label">⭐ ELF DER WOCHE · SAISON</div><div class="num" data-value="elf_of_week_season">–</div></div>
              <div class="stat" data-stat="yellow_cards"><div class="label">🟨 GELBE KARTEN</div><div class="num" data-value="yellow_cards">–</div></div>
              <div class="stat" data-stat="yellow_red_cards"><div class="label">🟨🟥 GELB-ROTE KARTEN</div><div class="num" data-value="yellow_red_cards">–</div></div>
              <div class="stat" data-stat="red_cards"><div class="label">🟥 ROTE KARTEN</div><div class="num" data-value="red_cards">–</div></div>
            </div>
          </div>
        </div>
        <section class="mvp-wrap" data-stat="mvp_score" hidden aria-label="MVP Score">
          <svg class="mvp-ring" viewBox="0 0 100 100" role="img" aria-label="MVP Score">
            <circle class="mvp-track" cx="50" cy="50" r="42"></circle>
            <circle class="mvp-progress" data-value="mvp-ring" cx="50" cy="50" r="42" stroke-dasharray="263.89" stroke-dashoffset="263.89"></circle>
            <text class="mvp-number" data-value="mvp-number" x="50" y="48">–</text><text class="mvp-caption" x="50" y="65">MVP</text>
          </svg>
          <div class="mvp-copy"><div class="mvp-title">Wertvollster Spieler</div><div class="mvp-description" data-value="mvp-description">Teamwertung auf Basis der Leistungsdaten</div><div class="mvp-meta" data-value="mvp-meta">MVP Score · keine Daten</div></div>
        </section>
        <div class="selectors"><select data-select="club" aria-label="Verein auswählen"></select><select data-select="season" aria-label="Saison auswählen"></select></div>
        <section class="manual-compare" data-value="manual-compare" hidden aria-label="Manueller Statistikvergleich">
          <div class="manual-compare-head"><div class="manual-compare-title">EIGENE PFLEGE · INTERNETVERGLEICH</div><button class="manual-compare-toggle" type="button" data-action="toggle-manual-compare" aria-expanded="false">Vergleich einblenden</button></div>
          <div class="manual-compare-content" data-value="manual-compare-content" hidden>
          <div class="manual-compare-grid">
            <div><span>Tore</span><strong data-value="manual-goals">–</strong><small data-value="external-goals">Internet: –</small><em data-value="goals-difference">–</em></div>
            <div><span>Vorlagen</span><strong data-value="manual-assists">–</strong><small data-value="external-assists">Internet: –</small><em data-value="assists-difference">–</em></div>
          </div>
          <div class="rwe-check" aria-label="Zusätzliche RWE-Gegenprüfung">
            <div><span>RWE Statistikseite</span><strong data-value="rwe-stats-check">–</strong></div>
            <div><span>RWE Karrieretabelle</span><strong data-value="rwe-career-check">–</strong></div>
          </div>
          <div class="manual-compare-foot" data-value="manual-compare-source">Vergleichsdaten werden geladen</div>
          </div>
        </section>
        <div class="foot"><span data-stat="minutes">Spielminuten: <strong data-value="minutes">–</strong></span><span data-stat="market_value" class="market-value" role="button" tabindex="0" aria-label="Marktwertverlauf öffnen" title="Klicken, um den Marktwertverlauf zu öffnen">Marktwert: <strong data-value="market_value">–</strong></span><span data-value="coverage">Karrieredaten</span></div>
        <div class="note" data-value="note">Assists werden quellenübergreifend geprüft.</div>
        <div class="source" data-value="source">Daten werden geladen</div>
      </div></ha-card>`;
    this._built = true;
    const compareToggle = this.querySelector('[data-action="toggle-manual-compare"]');
    const compareContent = this.querySelector('[data-value="manual-compare-content"]');
    compareToggle?.addEventListener("click", () => {
      const willHide = !compareContent.hidden;
      compareContent.hidden = willHide;
      compareToggle.textContent = willHide ? "Vergleich einblenden" : "Vergleich ausblenden";
      compareToggle.setAttribute("aria-expanded", String(!willHide));
    });
    this._applyVisibility();
    this._selectedClub = c.club || "Sportfreunde Siegen";
    this._selectedSeason = c.season || "2026/27";
    this.querySelector('[data-select="club"]').addEventListener("change", e => {
      this._selectedClub = e.target.value; this._selectedSeason = "all"; this._updateValues();
    });
    this.querySelector('[data-select="season"]').addEventListener("change", e => {
      this._selectedSeason = e.target.value; this._updateValues();
    });
    const marketValueNode = this.querySelector('[data-stat="market_value"]');
    const openMarketHistory = () => this._openMarketHistory();
    marketValueNode?.addEventListener("click", openMarketHistory);
    marketValueNode?.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openMarketHistory();
      }
    });
  }
  async _openMarketHistory() {
    if (!this._hass) return;
    const entityId = this.config.market_value_entity || "sensor.marktwert";
    const now = new Date();
    const start = new Date(now);
    start.setFullYear(start.getFullYear() - 5);
    const fmt = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 0 });
    const overlay = document.createElement("div");
    overlay.className = "mv-overlay";
    overlay.innerHTML = `
      <section class="mv-panel" role="dialog" aria-modal="true" aria-label="Marktwertentwicklung der letzten fünf Jahre">
        <div class="mv-head">
          <div><div class="mv-title">Marktwertentwicklung</div><div class="mv-sub">Elias Huth · letzte 5 Jahre</div></div>
          <button class="mv-close" type="button" aria-label="Schließen">×</button>
        </div>
        <div class="mv-current">–</div>
        <div class="mv-sub" data-value="mv-source">Monatlicher Verlauf · Quelle wird ermittelt</div>
        <div class="mv-content"><div class="mv-empty">Historische Werte werden geladen …</div></div>
        <div class="mv-legend">Es werden nur tatsächlich gespeicherte Messwerte angezeigt. Fehlende Monate werden nicht geschätzt.</div>
      </section>`;
    const close = () => overlay.remove();
    overlay.querySelector(".mv-close").addEventListener("click", close);
    overlay.addEventListener("click", event => { if (event.target === overlay) close(); });
    const esc = event => { if (event.key === "Escape") { close(); document.removeEventListener("keydown", esc); } };
    document.addEventListener("keydown", esc);
    this.appendChild(overlay);

    const currentEntity = this._hass.states?.[entityId];
    const statsEntity = this._hass.states?.[this.config.stats_entity || this.config.goals_entity];
    const currentAttrs = currentEntity?.attributes || {};
    const statsAttrs = statsEntity?.attributes || {};
    const separateState = currentEntity?.state;
    const currentRaw = separateState !== undefined && separateState !== null &&
      !["unknown", "unavailable", ""].includes(String(separateState))
      ? separateState
      : (currentAttrs.market_value ?? statsAttrs.market_value);
    const currentValue = Number(currentRaw);
    overlay.querySelector(".mv-current").textContent =
      Number.isFinite(currentValue) ? `${fmt.format(currentValue)} €` : "Kein aktueller Wert";

    try {
      let sourcePoints = [];
      const embeddedHistory = Array.isArray(currentAttrs.market_value_history) && currentAttrs.market_value_history.length
        ? currentAttrs.market_value_history
        : statsAttrs.market_value_history;
      if (Array.isArray(embeddedHistory) && embeddedHistory.length) {
        sourcePoints = embeddedHistory.map(item => {
          const rawDate = item.date || item.datum_mw || item.valuationDate;
          const rawValue = item.value ?? item.marketValue ?? item.mw;
          const dateText = String(rawDate || "");
          const date = /^\d{4}-\d{2}-\d{2}$/.test(dateText)
            ? new Date(`${dateText}T12:00:00`)
            : new Date(dateText);
          return { date, value: Number(rawValue) };
        });
        const source = currentAttrs.market_value_source || statsAttrs.market_value_source || "Transfermarkt";
        overlay.querySelector('[data-value="mv-source"]').textContent = `Historischer Verlauf · Quelle: ${source}`;
      } else {
        overlay.querySelector('[data-value="mv-source"]').textContent = "Monatlicher Verlauf · Quelle: Home-Assistant-Recorder";
        const history = await this._hass.callWS({
          type: "history/history_during_period",
          start_time: start.toISOString(),
          end_time: now.toISOString(),
          entity_ids: [currentEntity ? entityId : (this.config.stats_entity || this.config.goals_entity)],
          minimal_response: true,
          significant_changes_only: false,
          no_attributes: true
        });
        const rows = Array.isArray(history) ? (history[0] || []) : [];
        sourcePoints = rows.map(row => ({
          date: new Date(row.last_changed || row.last_updated),
          value: Number(row.state)
        }));
      }
      const monthly = new Map();
      for (const point of sourcePoints) {
        const value = Number(point.value);
        const date = point.date;
        if (!Number.isFinite(value) || Number.isNaN(date.getTime()) || date < start) continue;
        const key = `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,"0")}`;
        const previous = monthly.get(key);
        if (!previous || date > previous.date) monthly.set(key, { date, value });
      }
      const points = [...monthly.entries()].sort((a,b) => a[0].localeCompare(b[0])).map(([key,v]) => ({key,...v}));
      if (Number.isFinite(currentValue)) {
        const key = `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,"0")}`;
        const previous = points[points.length-1];
        if (!previous || previous.key !== key) points.push({key,date:now,value:currentValue});
        else points[points.length-1] = {key,date:now,value:currentValue};
      }
      const content = overlay.querySelector(".mv-content");
      if (points.length < 2) {
        content.innerHTML = `<div class="mv-empty">Für einen Verlauf über fünf Jahre sind noch nicht genügend gespeicherte Messpunkte vorhanden.<br><br>Aktuell liegen ${points.length} verwertbare Messpunkte vor. Neue Marktwertänderungen werden künftig ergänzt; ältere Werte erscheinen nur, wenn Home Assistant sie bereits gespeichert hat.</div>`;
        return;
      }
      const vals=points.map(p=>p.value);
      const highest=Math.max(...vals), lowest=Math.min(...vals);
      const previous=points.length>1 ? points[points.length-2].value : null;
      const latest=points[points.length-1].value;
      const delta=previous===null ? null : latest-previous;
      const deltaText=delta===null ? "Noch kein Vergleich" : `${delta>0?"+":""}${fmt.format(delta)} €`;
      const metrics=document.createElement("div");
      metrics.className="mv-metrics";
      metrics.innerHTML=`<div class="mv-metric"><span>Höchster Wert</span><strong>${fmt.format(highest)} €</strong></div><div class="mv-metric"><span>Niedrigster Wert</span><strong>${fmt.format(lowest)} €</strong></div><div class="mv-metric"><span>Veränderung zum vorherigen Eintrag</span><strong>${this._safe(deltaText)}</strong></div>`;
      content.before(metrics);
      const W=640,H=280,L=58,R=18,T=18,B=38;
      const min=lowest, max=highest;
      const spread=Math.max(1,max-min), pad=spread*.12;
      const lo=Math.max(0,min-pad), hi=max+pad;
      const x=i=>L+(i/(points.length-1))*(W-L-R);
      const y=v=>T+((hi-v)/(hi-lo))*(H-T-B);
      const poly=points.map((p,i)=>`${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
      const yTicks=Array.from({length:4},(_,i)=>lo+(hi-lo)*i/3);
      const grid=yTicks.map(v=>`<line x1="${L}" y1="${y(v)}" x2="${W-R}" y2="${y(v)}" stroke="var(--divider-color,rgba(127,127,127,.25))" stroke-dasharray="3 5"/><text class="mv-axis" x="${L-8}" y="${y(v)+4}" text-anchor="end">${fmt.format(v/1000)} Tsd.</text>`).join("");
      const first=points[0].date, last=points[points.length-1].date;
      const labels=[0,1,2,3,4,5].map(i=>{
        const d=new Date(start); d.setFullYear(start.getFullYear()+i);
        const px=L+(i/5)*(W-L-R);
        return `<text class="mv-axis" x="${px}" y="${H-10}" text-anchor="middle">${d.getFullYear()}</text>`;
      }).join("");
      const circles=points.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.value)}" r="3.2" fill="var(--accent-color,var(--primary-color))"><title>${p.date.toLocaleDateString("de-DE",{month:"long",year:"numeric"})}: ${fmt.format(p.value)} €</title></circle>`).join("");
      content.innerHTML=`<svg class="mv-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Marktwertverlauf der letzten fünf Jahre">${grid}<polyline points="${poly}" fill="none" stroke="var(--accent-color,var(--primary-color))" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>${circles}${labels}</svg><div class="mv-sub">${points.length} tatsächliche Messpunkte · erster Eintrag: ${first.toLocaleDateString("de-DE",{month:"short",year:"numeric"})} · letzter Eintrag: ${last.toLocaleDateString("de-DE",{month:"short",year:"numeric"})}</div>`;
    } catch (error) {
      overlay.querySelector(".mv-content").innerHTML =
        `<div class="mv-empty">Der Verlauf konnte nicht geladen werden.<br>${this._safe(error?.message || "Home Assistant hat die Historienabfrage abgelehnt.")}</div>`;
    }
  }
  _applyVisibility() {
    if (!this.config) return;
    const visibility = {
      goals: "show_goals",
      assists: "show_assists",
      matches: "show_matches",
      scorer: "show_scorer",
      elf_of_week_total: "show_elf_of_the_week",
      elf_of_week_season: "show_elf_of_the_week",
      yellow_cards: "show_yellow_cards",
      yellow_red_cards: "show_yellow_red_cards",
      red_cards: "show_red_cards",
      minutes: "show_minutes",
      market_value: "show_market_value",
      mvp_score: "show_mvp_score"
    };
    for (const [stat, option] of Object.entries(visibility)) {
      const node = this.querySelector(`[data-stat="${stat}"]`);
      if (node) node.hidden = this.config[option] === false;
    }
  }
  _updatePortrait() {
    const c=this.config;
    const portrait=this.querySelector('[data-value="portrait"]');
    if (!portrait) return;
    const clubPhotos=c.club_photos || {};
    const selected=clubPhotos[this._selectedClub] || clubPhotos[this._selectedClub.toLowerCase()] || c.photo || "";
    let img=portrait.querySelector("img");
    let placeholder=portrait.querySelector('[data-value="photo-placeholder"]');
    if (!selected) {
      if (img) img.remove();
      if (!placeholder) {
        placeholder=document.createElement("div");
        placeholder.className="placeholder";
        placeholder.dataset.value="photo-placeholder";
        placeholder.textContent="⚽";
        placeholder.setAttribute("aria-label","Kein Originalfoto für diesen Verein hinterlegt");
        portrait.appendChild(placeholder);
      }
      return;
    }
    if (!img) {
      img=document.createElement("img");
      img.className="photo";
      img.dataset.value="player-photo";
      img.loading="lazy";
      portrait.appendChild(img);
    }
    if (placeholder) placeholder.remove();
    if (img.getAttribute("src") !== selected) img.src=selected;
    img.alt=`${c.name} im Originaltrikot von ${this._selectedClub}`;
    img.onerror=()=>{
      img.remove();
      if (!portrait.querySelector('[data-value="photo-placeholder"]')) {
        const ph=document.createElement("div"); ph.className="placeholder"; ph.dataset.value="photo-placeholder"; ph.textContent="⚽";
        ph.setAttribute("aria-label",`Kein Foto für ${this._selectedClub} verfügbar`); portrait.appendChild(ph);
      }
    };
  }
  _updateValues() {
    if (!this._built || !this._hass) return;
    const c = this.config;
    const statsEntity = this._entityValue(c.stats_entity || c.goals_entity);
    const attrs = statsEntity.attrs || {};
    const configuredMarketEntity = this._entityValue(c.market_value_entity || "sensor.marktwert");
    const marketFromStats = attrs.market_value;
    const useConfiguredMarket = !configuredMarketEntity.missing && configuredMarketEntity.value !== "unknown" && configuredMarketEntity.value !== "unavailable";
    const marketRawValue = useConfiguredMarket ? configuredMarketEntity.value : marketFromStats;
    const marketAttrs = useConfiguredMarket ? (configuredMarketEntity.attrs || {}) : attrs;
    const marketNode = this.querySelector('[data-value="market_value"]');
    if (marketNode) {
      const rawMarket = marketRawValue === undefined || marketRawValue === null ? "–" : String(marketRawValue);
      const numericMarket = Number(rawMarket);
      const displayMarket = marketAttrs.market_value_display || (rawMarket !== "–" && Number.isFinite(numericMarket)
        ? (numericMarket >= 1000000
            ? new Intl.NumberFormat("de-DE", { maximumFractionDigits: 1 }).format(numericMarket / 1000000) + " Mio. €"
            : numericMarket >= 1000
              ? new Intl.NumberFormat("de-DE", { maximumFractionDigits: 0 }).format(numericMarket / 1000) + " Tsd. €"
              : new Intl.NumberFormat("de-DE", { maximumFractionDigits: 0 }).format(numericMarket) + " €")
        : rawMarket);
      marketNode.textContent = displayMarket === "" ? "–" : displayMarket;
    }
    const elfCareerEntity = this._entityValue(c.elf_of_week_entity || "sensor.elf_der_woche");
    const elfSeasonEntity = this._entityValue(c.elf_of_week_season_entity || "sensor.elf_der_woche_saison");
    const elfCareerNode = this.querySelector('[data-value="elf_of_week_total"]');
    const elfSeasonNode = this.querySelector('[data-value="elf_of_week_season"]');
    if (elfCareerNode) elfCareerNode.textContent = elfCareerEntity.missing ? "–" : elfCareerEntity.value;
    if (elfSeasonNode) elfSeasonNode.textContent = elfSeasonEntity.missing ? "–" : elfSeasonEntity.value;
    const mvpSection = this.querySelector('[data-stat="mvp_score"]');
    const mvpEntityId = c.mvp_entity || "";
    const mvpEntity = mvpEntityId ? this._entityValue(mvpEntityId) : { missing: true, value: "–", attrs: {} };
    const mvpRaw = Number(mvpEntity.value);
    const mvpValid = !!mvpEntityId && !mvpEntity.missing && !["unknown", "unavailable", "Entität fehlt", ""].includes(String(mvpEntity.value)) && Number.isFinite(mvpRaw);
    if (mvpSection) {
      mvpSection.hidden = c.show_mvp_score === false || !mvpValid;
      if (mvpValid) {
        const score = Math.max(0, Math.min(100, mvpRaw));
        const circumference = 2 * Math.PI * 42;
        const ring = this.querySelector('[data-value="mvp-ring"]');
        const number = this.querySelector('[data-value="mvp-number"]');
        const description = this.querySelector('[data-value="mvp-description"]');
        const meta = this.querySelector('[data-value="mvp-meta"]');
        if (ring) { ring.style.strokeDasharray = String(circumference); ring.style.strokeDashoffset = String(circumference * (1 - score / 100)); ring.style.stroke = score >= 75 ? "#39b94d" : score >= 45 ? "#f0a52b" : "#e05b55"; }
        if (number) number.textContent = `${Math.round(score)}`;
        if (description) description.textContent = mvpEntity.attrs?.description || `${c.name} erreicht einen MVP-Wert von ${Math.round(score)} %.`;
        if (meta) { const updated = mvpEntity.attrs?.last_updated || mvpEntity.attrs?.updated_at || mvpEntity.attrs?.stand; const sourceName = mvpEntity.attrs?.source || mvpEntity.attrs?.attribution || "MVP-Datenquelle"; meta.textContent = updated ? `${sourceName} · Stand: ${String(updated)}` : sourceName; }
      }
    }
    const clubs = attrs.career_clubs || [];
    const records = attrs.career_records || [];
    const clubSelect = this.querySelector('[data-select="club"]');
    const seasonSelect = this.querySelector('[data-select="season"]');
    const clubOptions = clubs.length ? clubs : [{club:c.club || "Sportfreunde Siegen",level:"Aktueller Verein",data_available:false}];
    if (clubSelect) {
      const signature = JSON.stringify(clubOptions.map(x=>[x.club,x.level,x.data_available]));
      if (clubSelect.dataset.signature !== signature) {
        // Build options with DOM nodes so values and visible labels stay distinct.
        const fragment = document.createDocumentFragment();
        for (const item of clubOptions) {
          const option = document.createElement("option");
          option.value = String(item.club ?? "");
          option.textContent = `${item.club ?? ""}${item.data_available ? "" : " · keine Detaildaten"}`;
          fragment.appendChild(option);
        }
        clubSelect.replaceChildren(fragment);
        clubSelect.dataset.signature = signature;
      }      if (!clubOptions.some(x=>x.club===this._selectedClub)) this._selectedClub = clubOptions.find(x=>x.club===c.club)?.club || clubOptions[0].club;
      // Do not assign the value on every Home Assistant state update.
      // Reassigning an unchanged native select can dismiss its open popup.
      if (clubSelect.value !== this._selectedClub) {
        clubSelect.value = this._selectedClub;
      }
    }
    const selectedRows = records.filter(r=>r.club===this._selectedClub).map(r=>({...r}));
    const hasCareerRecords = selectedRows.length > 0;
    const manualSeasonSetting = attrs.manual_season || "2026/27";
    const normalizeSeason = value => {
      const text = String(value || "").trim();
      const match = text.match(/^(\d{2})\/(\d{2})$/);
      return match ? `20${match[1]}/${match[2]}` : text;
    };
    const manualSeasonNormalized = normalizeSeason(manualSeasonSetting);
    const isManualClub = this._selectedClub === (attrs.club || c.club || "Sportfreunde Siegen");
    if (isManualClub && attrs.manual_goals !== undefined && attrs.manual_assists !== undefined) {
      // Collapse duplicate RWE career rows for the current club/season before
      // presenting or summing career totals. The supplied RWE export contains
      // two 26/27 rows for Sportfreunde Siegen (19 + 2 appearances); leaving
      // both rows separate would double-count the season when "Alle Saisons"
      // is selected.
      const currentRows = selectedRows.filter(r => normalizeSeason(r.season) === manualSeasonNormalized);
      const aggregate = key => {
        const values = currentRows.map(r => r[key]).filter(v => v !== null && v !== undefined && Number.isFinite(Number(v)));
        return values.length ? values.reduce((sum, value) => sum + Number(value), 0) : null;
      };
      const collapsed = {
        season: manualSeasonSetting, club: this._selectedClub,
        appearances: aggregate("appearances"), minutes: aggregate("minutes"),
        yellow_cards: aggregate("yellow_cards"), yellow_red_cards: aggregate("yellow_red_cards"),
        red_cards: aggregate("red_cards"),
        source: currentRows.length ? "RWE-Karrieretabelle · Saisonzeilen zusammengeführt" : "Manuelle Saisonpflege",
        data_available: true, manual_override: true
      };
      // Use the highest verified value from the source comparison for the
      // current season. Fall back to the manually maintained value only when
      // no external comparison value is available.
      collapsed.goals = attrs.comparison_goals !== null && attrs.comparison_goals !== undefined
        ? Number(attrs.comparison_goals) : Number(attrs.manual_goals);
      collapsed.assists = attrs.comparison_assists !== null && attrs.comparison_assists !== undefined
        ? Number(attrs.comparison_assists) : Number(attrs.manual_assists);
      const otherRows = selectedRows.filter(r => normalizeSeason(r.season) !== manualSeasonNormalized);
      selectedRows.splice(0, selectedRows.length, ...otherRows, collapsed);
    }
    const seasons = [...new Set(selectedRows.map(x=>x.season))].sort();
    if (seasonSelect) {
      const signature = JSON.stringify(seasons);
      if (seasonSelect.dataset.signature !== signature) {
        const fragment = document.createDocumentFragment();
        const allOption = document.createElement("option");
        allOption.value = "all";
        allOption.textContent = "Alle Saisons";
        fragment.appendChild(allOption);
        for (const season of seasons) {
          const option = document.createElement("option");
          option.value = String(season);
          option.textContent = String(season);
          fragment.appendChild(option);
        }
        seasonSelect.replaceChildren(fragment);
        seasonSelect.dataset.signature = signature;
      }      const selectedSeasonExists = seasons.some(x => normalizeSeason(x) === normalizeSeason(this._selectedSeason));
      if (this._selectedSeason !== "all" && !selectedSeasonExists) {
        const preferredSeason = seasons.find(x => normalizeSeason(x) === manualSeasonNormalized);
        this._selectedSeason = preferredSeason || "all";
      }
      if (seasonSelect.value !== this._selectedSeason) {
        seasonSelect.value = this._selectedSeason;
      }
    }
    let rows = this._selectedSeason === "all"
      ? (hasCareerRecords ? selectedRows : [])
      : selectedRows.filter(r=>normalizeSeason(r.season)===normalizeSeason(this._selectedSeason));
    const sum = key => rows.length ? rows.reduce((a,r)=>a+(Number(r[key])||0),0) : null;
    const chosen = {
      goals:sum("goals"), assists:sum("assists"), matches:sum("appearances"),
      scorer:(sum("goals")===null || sum("assists")===null) ? null : sum("goals")+sum("assists"),
      yellow_cards:sum("yellow_cards"), yellow_red_cards:sum("yellow_red_cards"),
      red_cards:sum("red_cards"), minutes:sum("minutes")
    };
    // For the current manually maintained season, display the highest
    // verified comparison value (max across available providers), not just
    // Transfermarkt. Keep the manual value as fallback if no provider reports
    // a value. The comparison panel and headline stats now share one value.
    const currentManualSeason = attrs.manual_season || "2026/27";
    const selectedIsManualSeason = normalizeSeason(this._selectedSeason) === normalizeSeason(currentManualSeason);
    if (selectedIsManualSeason && isManualClub) {
      if (attrs.comparison_goals !== undefined && attrs.comparison_goals !== null) {
        chosen.goals = Number(attrs.comparison_goals);
      }
      if (attrs.comparison_assists !== undefined && attrs.comparison_assists !== null) {
        chosen.assists = Number(attrs.comparison_assists);
      }
      chosen.scorer = chosen.goals === null || chosen.assists === null ? null : chosen.goals + chosen.assists;

      // For the current season, use the explicitly configured live sensors
      // for appearances and minutes. Career-history rows may not contain
      // Transfermarkt values, even when the dedicated sensors do.
      const liveMatches = this._entityValue(c.matches_entity);
      const liveMinutes = this._entityValue(c.minutes_entity);
      if (!liveMatches.missing && Number.isFinite(Number(liveMatches.value))) {
        chosen.matches = Number(liveMatches.value);
      }
      if (!liveMinutes.missing && Number.isFinite(Number(liveMinutes.value))) {
        chosen.minutes = Number(liveMinutes.value);
      }
    }
    const keys = ["goals","assists","matches","scorer","yellow_cards","yellow_red_cards","red_cards","minutes"];
    for (const key of keys) {
      const node=this.querySelector(`[data-value="${key}"]`);
      if (node) node.textContent = chosen[key] === null || chosen[key] === undefined || chosen[key] === "" ? "–" : (key==="minutes" ? `${chosen[key]}′` : String(chosen[key]));
    }
    const clubMeta=clubOptions.find(x=>x.club===this._selectedClub);
    const clubNode=this.querySelector(".club");
    if (clubNode) clubNode.textContent=this._selectedClub + (clubMeta?.level ? ` · ${clubMeta.level}` : "");
    this._updatePortrait();
    const seasonLabel=this.querySelector('[data-value="season-label"]');
    if (seasonLabel) seasonLabel.textContent = this._selectedSeason === "all" ? "ALLE SAISONS" : `SAISON ${this._selectedSeason}`;
    const coverage=this.querySelector('[data-value="coverage"]');
    if (coverage) coverage.textContent = rows.length
      ? `${rows.length} Saison${rows.length===1?"":"en"} · ${this._selectedSeason==="all"?"Gesamt":this._selectedSeason}${rows.some(r=>r.manual_override) ? " · manuelle Saisonwerte berücksichtigt" : ""}`
      : "Keine verlässlichen Detaildaten verfügbar";
    const note=this.querySelector('[data-value="note"]');
    if (note) note.textContent = rows.length ? "Vereins- und Saisonwerte laut Karrieretabelle; fehlende Werte werden nicht als 0 gewertet." : "Für diese Station sind derzeit keine belastbaren Einzelstatistiken verfügbar.";
    const source=this.querySelector('[data-value="source"]');
    if (source) {
      const tmDirect = ["ok_total_row", "ok_season_row", "ok_competition_sum"].includes(attrs.transfermarkt_status);
      source.textContent = tmDirect
        ? "Pflichtspiele (Liga + Pokal): Transfermarkt REST API · RWE separat als Gegenprüfung"
        : (isManualClub && attrs.manual_goals !== undefined
          ? "Tore/Vorlagen 2026/27: eigene Saisonpflege · externe Vergleichswerte separat ausgewiesen"
          : (attrs.career_source ? `Datenquelle: ${attrs.career_source}` : "Karriere-Daten werden geladen"));
    }
    const manualPanel = this.querySelector('[data-value="manual-compare"]');
    const manualSeason = attrs.manual_season || "2026/27";
    const manualVisible = this._selectedClub === (attrs.club || c.club || "Sportfreunde Siegen") &&
      (this._selectedSeason === "all" || this._selectedSeason === manualSeason || this._selectedSeason === manualSeason.replace("20", ""));
    if (manualPanel) {
      manualPanel.hidden = !manualVisible || attrs.manual_goals === undefined || attrs.manual_assists === undefined;
      if (!manualPanel.hidden) {
        const setText=(key,value)=>{const n=this.querySelector(`[data-value="${key}"]`);if(n)n.textContent=value;};
        setText("manual-goals", attrs.manual_goals);
        setText("manual-assists", attrs.manual_assists);
        const comparisonSource = attrs.comparison_source || "Internet";
        const comparisonGoals = attrs.comparison_goals;
        const comparisonAssists = attrs.comparison_assists;
        setText("external-goals", `${comparisonSource}: ${comparisonGoals ?? "–"}`);
        setText("external-assists", `${comparisonSource}: ${comparisonAssists ?? "–"}`);
        const gd = attrs.goals_difference_comparison;
        const ad = attrs.assists_difference_comparison;
        setText("goals-difference", gd === undefined || gd === null ? "Keine Vergleichsdaten" : `Differenz: ${gd > 0 ? "+" : ""}${gd}`);
        setText("assists-difference", ad === undefined || ad === null ? "Keine Vergleichsdaten" : `Differenz: ${ad > 0 ? "+" : ""}${ad}`);
        const rweStatsGoals = attrs.external_goals_rwe;
        const rweStatsAssists = attrs.external_assists_rwe;
        const rweCareerGoals = attrs.rwe_career_season_goals;
        const rweCareerAssists = attrs.rwe_career_season_assists;
        setText("rwe-stats-check", `${rweStatsGoals ?? "–"} T · ${rweStatsAssists ?? "–"} V`);
        setText("rwe-career-check", `${rweCareerGoals ?? "–"} T · ${rweCareerAssists ?? "–"} V`);
        setText("manual-compare-source", `Pflichtspiele: Liga und Pokal · Manuelle Pflege ${manualSeason} · ${comparisonSource} ist führend. RWE-Quellen werden getrennt als Gegenprüfung angezeigt.`);
      }
    }
    // Keep the live current-season sensor display as a fallback only for the
    // currently selected club when no career-history rows were returned.
    if (!rows.length && this._selectedSeason !== "all" && this._selectedClub === (c.club || "Sportfreunde Siegen")) {
      const fallback={goals:c.goals_entity,assists:c.assists_entity,matches:c.matches_entity,scorer:c.scorer_entity,
        yellow_cards:c.yellow_cards_entity,yellow_red_cards:c.yellow_red_cards_entity,red_cards:c.red_cards_entity,minutes:c.minutes_entity};
      for (const [key,id] of Object.entries(fallback)) {
        const v=this._entityValue(id); const node=this.querySelector(`[data-value="${key}"]`);
        if (node) node.textContent = v.missing ? "–" : (key === "minutes" ? `${v.value}′` : v.value);
      }
    }
  }
}

class FootballPlayerGlassCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...FootballPlayerGlassCard.getStubConfig(), ...config };
    this._render();
  }
  set hass(hass) {
    this._hass = hass;
    this._render();
  }
  _render() {
    if (!this._config || !this._hass) return;
    if (!this._form) {
      this.innerHTML = `<ha-form></ha-form>`;
      this._form = this.querySelector("ha-form");
      this._form.addEventListener("value-changed", (event) => {
        const config = { ...this._config, ...event.detail.value };
        this._config = config;
        this.dispatchEvent(new CustomEvent("config-changed", {
          detail: { config }, bubbles: true, composed: true
        }));
      });
    }
    this._form.hass = this._hass;
    this._form.data = this._config;
    this._form.schema = [
      { name: "name", label: "Spielername", selector: { text: {} } },
      { name: "club", label: "Standardverein", selector: { text: {} } },
      { name: "photo", label: "Standardfoto (lokaler Pfad oder URL)", selector: { text: {} } },
      { name: "competition", label: "Wettbewerbsbezeichnung", selector: { text: {} } },
      { name: "season", label: "Standardsaison", selector: { text: {} } },
      { name: "goals_entity", label: "Tore – Entität", selector: { entity: {} } },
      { name: "assists_entity", label: "Vorlagen – Entität", selector: { entity: {} } },
      { name: "matches_entity", label: "Einsätze – Entität", selector: { entity: {} } },
      { name: "scorer_entity", label: "Scorerpunkte – Entität", selector: { entity: {} } },
      { name: "minutes_entity", label: "Spielminuten – Entität", selector: { entity: {} } },
      { name: "yellow_cards_entity", label: "Gelbe Karten – Entität", selector: { entity: {} } },
      { name: "yellow_red_cards_entity", label: "Gelb-Rote Karten – Entität", selector: { entity: {} } },
      { name: "red_cards_entity", label: "Rote Karten – Entität", selector: { entity: {} } },
      { name: "market_value_entity", label: "Marktwert – Entität", selector: { entity: {} } },
      { name: "mvp_entity", label: "MVP Score – Entität (0–100)", selector: { entity: {} } },
      { name: "elf_of_week_entity", label: "Elf der Woche – Karriere", selector: { entity: {} } },
      { name: "elf_of_week_season_entity", label: "Elf der Woche – Saison", selector: { entity: {} } },
      { name: "show_goals", label: "Tore anzeigen", selector: { boolean: {} } },
      { name: "show_assists", label: "Vorlagen anzeigen", selector: { boolean: {} } },
      { name: "show_matches", label: "Einsätze anzeigen", selector: { boolean: {} } },
      { name: "show_scorer", label: "Scorerpunkte anzeigen", selector: { boolean: {} } },
      { name: "show_yellow_cards", label: "Gelbe Karten anzeigen", selector: { boolean: {} } },
      { name: "show_yellow_red_cards", label: "Gelb-Rote Karten anzeigen", selector: { boolean: {} } },
      { name: "show_red_cards", label: "Rote Karten anzeigen", selector: { boolean: {} } },
      { name: "show_minutes", label: "Spielminuten anzeigen", selector: { boolean: {} } },
      { name: "show_market_value", label: "Marktwert anzeigen", selector: { boolean: {} } },
      { name: "show_mvp_score", label: "MVP Score anzeigen", selector: { boolean: {} } },
      { name: "show_elf_of_the_week", label: "Elf der Woche anzeigen", selector: { boolean: {} } }
    ];
  }
}
if (!customElements.get("football-player-glass-card-editor")) {
  customElements.define("football-player-glass-card-editor", FootballPlayerGlassCardEditor);
}

if (!customElements.get("football-player-glass-card")) {
  customElements.define("football-player-glass-card", FootballPlayerGlassCard);
}
window.customCards = window.customCards || [];
window.customCards.push({
  type:"football-player-glass-card",
  name:"Football Player Glass Card",
  description:"Liquid-Glass-Spielerkarte mit Foto links und Leistungsdaten rechts.",
  preview:true
});
