/* Football Player Glass Card 1.8.0 – Marktwert optional einblendbar */
class FootballPlayerGlassCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("football-player-glass-card-editor");
  }
  static getStubConfig() {
    return {
      name: "Elias Huth",
      club: "Sportfreunde Siegen",
      goals_entity: "sensor.football_player_tore_alle_spiele",
      assists_entity: "sensor.football_player_assists_mindestens",
      show_goals: true,
      show_assists: true,
      show_matches: true,
      show_scorer: true,
      show_yellow_cards: true,
      show_yellow_red_cards: true,
      show_red_cards: true,
      show_minutes: true,
      market_value_entity: "sensor.football_player_marktwert",
      show_market_value: true
    };
  }
  setConfig(config) {
    if (!config.goals_entity || !config.assists_entity) {
      throw new Error("Bitte goals_entity und assists_entity konfigurieren.");
    }
    this.config = {
      name: "Elias Huth", club: "Sportfreunde Siegen",
      competition: "Alle Saisonspiele", season: "2026/27",
      goals_entity: "sensor.football_player_tore_alle_spiele",
      assists_entity: "sensor.football_player_assists_mindestens",
      scorer_entity: "sensor.football_player_scorerpunkte_mindestens",
      matches_entity: "sensor.football_player_einsatze_alle_spiele",
      minutes_entity: "sensor.football_player_spielminuten_alle_spiele",
      yellow_cards_entity: "sensor.football_player_gelbe_karten_alle_spiele",
      red_cards_entity: "sensor.football_player_rote_karten_alle_spiele",
      yellow_red_cards_entity: "sensor.football_player_gelb_rote_karten_alle_spiele",
      stats_entity: config.goals_entity,
      show_goals: true,
      show_assists: true,
      show_matches: true,
      show_scorer: true,
      show_yellow_cards: true,
      show_yellow_red_cards: true,
      show_red_cards: true,
      show_minutes: true,
      market_value_entity: "sensor.football_player_marktwert",
      show_market_value: true,
      photo: "",
      // Direct image sources found on the respective publishers' pages.
      // If no verified portrait is available, the card falls back to config.photo.
      club_photos: {
        "Sportfreunde Siegen": "https://images.ebcdn.de/club-1374/ArticleTeaser_109516.jpg?format=webp&height=1600&mode=crop&v=1&width=2560",
        "Vitesse Arnheim": "https://images.gelderlander.nl/ZmU0ZmE5MDY5YTRjNDc3ZGVmNDYvZGlvLzI2NDMxOTY5My9maXQtd2lkdGgvODAw/vitesse-aanvaller-elias-huth-op-archiefbeeld-in-actie-tegen-roda-jc"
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
    if (!entity) return { value: "Entität fehlt", missing: true, attrs: {} };
    if (entity.state === "unknown") return { value: "Lädt …", missing: false, attrs: entity.attributes || {} };
    if (entity.state === "unavailable") return { value: "Nicht verfügbar", missing: false, attrs: entity.attributes || {} };
    return { value: entity.state, missing: false, attrs: entity.attributes || {} };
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
      .num{margin-top:3px;font-size:25px;line-height:1.05;font-weight:780;font-variant-numeric:tabular-nums;white-space:nowrap}
      .selectors{display:flex;gap:8px;margin:12px 0 2px;flex-wrap:wrap}
      .selectors select{min-width:0;flex:1;padding:8px 10px;border-radius:11px;color:var(--primary-text-color);background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.18);font:inherit;font-size:12px;}
      .market-value{cursor:pointer;text-decoration:underline;text-decoration-style:dotted;text-underline-offset:3px}.market-value:focus-visible{outline:2px solid var(--primary-color);outline-offset:3px;border-radius:4px}
      .foot{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;font-size:11px;opacity:.72}
      .note{font-size:10px;line-height:1.4;opacity:.62;margin-top:8px}
      .source{font-size:10px;opacity:.48;margin-top:8px}.stat[hidden],[data-stat][hidden]{display:none!important}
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
              <div class="stat" data-stat="yellow_cards"><div class="label">🟨 GELBE KARTEN</div><div class="num" data-value="yellow_cards">–</div></div>
              <div class="stat" data-stat="yellow_red_cards"><div class="label">🟨🟥 GELB-ROTE KARTEN</div><div class="num" data-value="yellow_red_cards">–</div></div>
              <div class="stat" data-stat="red_cards"><div class="label">🟥 ROTE KARTEN</div><div class="num" data-value="red_cards">–</div></div>
            </div>
          </div>
        </div>
        <div class="selectors"><select data-select="club" aria-label="Verein auswählen"></select><select data-select="season" aria-label="Saison auswählen"></select></div>
        <div class="foot"><span data-stat="minutes">Spielminuten: <strong data-value="minutes">–</strong></span><span data-stat="market_value" class="market-value" role="button" tabindex="0" aria-label="Marktwertverlauf öffnen" title="Klicken, um den Marktwertverlauf zu öffnen">Marktwert: <strong data-value="market_value">–</strong></span><span data-value="coverage">Karrieredaten</span></div>
        <div class="note" data-value="note">Assists werden quellenübergreifend geprüft.</div>
        <div class="source" data-value="source">Daten werden geladen</div>
      </div></ha-card>`;
    this._built = true;
    this._applyVisibility();
    this._selectedClub = c.club || "Sportfreunde Siegen";
    this._selectedSeason = "all";
    this.querySelector('[data-select="club"]').addEventListener("change", e => {
      this._selectedClub = e.target.value; this._selectedSeason = "all"; this._updateValues();
    });
    this.querySelector('[data-select="season"]').addEventListener("change", e => {
      this._selectedSeason = e.target.value; this._updateValues();
    });
    const marketValueNode = this.querySelector('[data-stat="market_value"]');
    const openMarketHistory = () => {
      const entityId = this.config.market_value_entity || "sensor.football_player_marktwert";
      this.dispatchEvent(new CustomEvent("hass-more-info", {
        detail: { entityId }, bubbles: true, composed: true
      }));
    };
    marketValueNode?.addEventListener("click", openMarketHistory);
    marketValueNode?.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openMarketHistory();
      }
    });
  }
  _applyVisibility() {
    if (!this.config) return;
    const visibility = {
      goals: "show_goals",
      assists: "show_assists",
      matches: "show_matches",
      scorer: "show_scorer",
      yellow_cards: "show_yellow_cards",
      yellow_red_cards: "show_yellow_red_cards",
      red_cards: "show_red_cards",
      minutes: "show_minutes",
      market_value: "show_market_value"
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
    const marketEntity = this._entityValue(c.market_value_entity || "sensor.football_player_marktwert");
    const marketNode = this.querySelector('[data-value="market_value"]');
    if (marketNode) {
      const rawMarket = marketEntity.missing || ["unknown", "unavailable", "Entität fehlt"].includes(String(marketEntity.value)) ? "–" : String(marketEntity.value);
      marketNode.textContent = rawMarket === "" ? "–" : rawMarket;
    }
    const clubs = attrs.career_clubs || [];
    const records = attrs.career_records || [];
    const clubSelect = this.querySelector('[data-select="club"]');
    const seasonSelect = this.querySelector('[data-select="season"]');
    const clubOptions = clubs.length ? clubs : [{club:c.club || "Sportfreunde Siegen",level:"Aktueller Verein",data_available:false}];
    if (clubSelect) {
      const signature = JSON.stringify(clubOptions.map(x=>[x.club,x.level,x.data_available]));
      if (clubSelect.dataset.signature !== signature) {
        clubSelect.innerHTML = clubOptions.map(x=>`<option value="${this._safe(x.club)}">${this._safe(x.club)}${x.data_available ? "" : " · keine Detaildaten"}</option>`).join("");
        clubSelect.dataset.signature = signature;
      }
      if (!clubOptions.some(x=>x.club===this._selectedClub)) this._selectedClub = clubOptions.find(x=>x.club===c.club)?.club || clubOptions[0].club;
      // Do not assign the value on every Home Assistant state update.
      // Reassigning an unchanged native select can dismiss its open popup.
      if (clubSelect.value !== this._selectedClub) {
        clubSelect.value = this._selectedClub;
      }
    }
    const selectedRows = records.filter(r=>r.club===this._selectedClub);
    const seasons = [...new Set(selectedRows.map(r=>r.season))].sort();
    if (seasonSelect) {
      const signature = JSON.stringify(seasons);
      if (seasonSelect.dataset.signature !== signature) {
        seasonSelect.innerHTML = `<option value="all">Alle Saisons</option>` + seasons.map(x=>`<option value="${this._safe(x)}">${this._safe(x)}</option>`).join("");
        seasonSelect.dataset.signature = signature;
      }
      if (this._selectedSeason !== "all" && !seasons.includes(this._selectedSeason)) this._selectedSeason="all";
      if (seasonSelect.value !== this._selectedSeason) {
        seasonSelect.value = this._selectedSeason;
      }
    }
    let rows = this._selectedSeason === "all" ? selectedRows : selectedRows.filter(r=>r.season===this._selectedSeason);
    const sum = key => rows.length ? rows.reduce((a,r)=>a+(Number(r[key])||0),0) : null;
    const chosen = {
      goals:sum("goals"), assists:sum("assists"), matches:sum("appearances"),
      scorer:(sum("goals")===null || sum("assists")===null) ? null : sum("goals")+sum("assists"),
      yellow_cards:sum("yellow_cards"), yellow_red_cards:sum("yellow_red_cards"),
      red_cards:sum("red_cards"), minutes:sum("minutes")
    };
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
    if (coverage) coverage.textContent = rows.length ? `${rows.length} Saison${rows.length===1?"":"en"} · ${this._selectedSeason==="all"?"Gesamt":this._selectedSeason}` : "Keine verlässlichen Detaildaten verfügbar";
    const note=this.querySelector('[data-value="note"]');
    if (note) note.textContent = rows.length ? "Vereins- und Saisonwerte laut Karrieretabelle; fehlende Werte werden nicht als 0 gewertet." : "Für diese Station sind derzeit keine belastbaren Einzelstatistiken verfügbar.";
    const source=this.querySelector('[data-value="source"]');
    if (source) source.textContent = attrs.career_source ? `Datenquelle: ${attrs.career_source}` : "Karriere-Daten werden geladen";
    // Keep the live current-season sensor display as a fallback only for the
    // currently selected club when no career-history rows were returned.
    if (!rows.length && this._selectedClub === (c.club || "Sportfreunde Siegen")) {
      const fallback={goals:c.goals_entity,assists:c.assists_entity,matches:c.matches_entity,scorer:c.scorer_entity,
        yellow_cards:c.yellow_cards_entity,yellow_red_cards:c.yellow_red_cards_entity,red_cards:c.red_cards_entity,minutes:c.minutes_entity};
      for (const [key,id] of Object.entries(fallback)) {
        const v=this._entityValue(id); const node=this.querySelector(`[data-value="${key}"]`);
        if (node) node.textContent=v.missing?"–":v.value;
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
      { name: "show_goals", label: "Tore anzeigen", selector: { boolean: {} } },
      { name: "show_assists", label: "Vorlagen anzeigen", selector: { boolean: {} } },
      { name: "show_matches", label: "Einsätze anzeigen", selector: { boolean: {} } },
      { name: "show_scorer", label: "Scorerpunkte anzeigen", selector: { boolean: {} } },
      { name: "show_yellow_cards", label: "Gelbe Karten anzeigen", selector: { boolean: {} } },
      { name: "show_yellow_red_cards", label: "Gelb-Rote Karten anzeigen", selector: { boolean: {} } },
      { name: "show_red_cards", label: "Rote Karten anzeigen", selector: { boolean: {} } },
      { name: "show_minutes", label: "Spielminuten anzeigen", selector: { boolean: {} } },
      { name: "show_market_value", label: "Marktwert anzeigen", selector: { boolean: {} } }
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
