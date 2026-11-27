/* Football Player Glass Card 1.2.2 */
class FootballPlayerGlassCard extends HTMLElement {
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
      photo: "", ...config,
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
      .details{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:9px}
      .name{font-size:21px;font-weight:760;line-height:1.12}.club{margin-top:4px;opacity:.72;font-size:12px}
      .stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 12px}
      .stat{min-width:0;padding:7px 8px;border-radius:12px;background:rgba(255,255,255,.075);border:1px solid rgba(255,255,255,.085)}
      .label{font-size:9px;line-height:1.25;letter-spacing:.45px;opacity:.7}
      .num{margin-top:3px;font-size:25px;line-height:1.05;font-weight:780;font-variant-numeric:tabular-nums;white-space:nowrap}
      .foot{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;font-size:11px;opacity:.72}
      .note{font-size:10px;line-height:1.4;opacity:.62;margin-top:8px}
      .source{font-size:10px;opacity:.48;margin-top:8px}
      @media(max-width:360px){.fp{padding:12px}.profile{gap:9px}.photo,.placeholder{width:88px;height:124px;flex-basis:88px}.name{font-size:18px}.num{font-size:22px}.stats{gap:6px}.stat{padding:6px}}
      </style><div class="fp">
        <div class="top"><span class="pill">${this._safe(c.competition)}</span><span>SAISON ${this._safe(c.season)}</span></div>
        <div class="profile">
          ${c.photo ? `<img class="photo" src="${this._safe(c.photo)}" alt="${this._safe(c.name)}" loading="lazy">` : `<div class="placeholder" aria-label="Kein Spielerfoto hinterlegt">⚽</div>`}
          <div class="details">
            <div><div class="name">${this._safe(c.name)}</div><div class="club">${this._safe(c.club)}</div></div>
            <div class="stats">
              <div class="stat"><div class="label">⚽ TORE</div><div class="num" data-value="goals">–</div></div>
              <div class="stat"><div class="label">🅰 VORLAGEN*</div><div class="num" data-value="assists">–</div></div>
              <div class="stat"><div class="label">EINSÄTZE</div><div class="num" data-value="matches">–</div></div>
              <div class="stat"><div class="label">SCORERPUNKTE*</div><div class="num" data-value="scorer">–</div></div>
              <div class="stat"><div class="label">🟨 GELBE KARTEN</div><div class="num" data-value="yellow_cards">–</div></div>
              <div class="stat"><div class="label">🟥 ROTE KARTEN</div><div class="num" data-value="red_cards">–</div></div>
            </div>
          </div>
        </div>
        <div class="foot"><span>Spielminuten: <strong data-value="minutes">–</strong></span><span>* mindestens</span></div>
        <div class="note" data-value="note">Assists werden quellenübergreifend geprüft.</div>
        <div class="source" data-value="source">Daten werden geladen</div>
      </div></ha-card>`;
    this._built = true;
  }
  _updateValues() {
    if (!this._built || !this._hass) return;
    const c = this.config;
    const mapping = {
      goals: c.goals_entity, assists: c.assists_entity,
      scorer: c.scorer_entity, matches: c.matches_entity,
      minutes: c.minutes_entity,
      yellow_cards: c.yellow_cards_entity,
      red_cards: c.red_cards_entity
    };
    let missing = [];
    for (const [key, entityId] of Object.entries(mapping)) {
      const result = this._entityValue(entityId);
      const node = this.querySelector(`[data-value="${key}"]`);
      if (node) node.textContent = key === "minutes" && !result.missing && !["Lädt …","Nicht verfügbar"].includes(result.value) ? `${result.value}′` : result.value;
      if (result.missing) missing.push(`${key}: ${entityId}`);
    }
    const assist = this._entityValue(c.assists_entity);
    const note = this.querySelector('[data-value="note"]');
    if (note) note.textContent = assist.attrs.assists_coverage || "Assists werden quellenübergreifend geprüft.";
    const goals = this._entityValue(c.goals_entity);
    const source = this.querySelector('[data-value="source"]');
    if (source) {
      const updated = goals.attrs.last_updated;
      const stamp = updated ? new Date(updated).toLocaleString("de-DE", {day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}) : "Noch kein Zeitstempel";
      source.textContent = missing.length ? `Nicht gefundene Entitäten: ${missing.join(" · ")}` : `Letztes Update: ${stamp} · RWE-Portal + Assist-Rankings`;
    }
  }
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
