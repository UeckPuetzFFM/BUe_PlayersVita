/* Football Player Glass Card 1.2.0 */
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
      photo: "", ...config,
    };
  }
  set hass(hass) { this._hass = hass; this.render(); }
  getCardSize() { return 3; }
  _state(id) {
    const s = this._hass?.states?.[id];
    return !s || ["unknown", "unavailable"].includes(s.state) ? "–" : s.state;
  }
  _attrs(id) { return this._hass?.states?.[id]?.attributes || {}; }
  _safe(v) {
    return String(v ?? "").replace(/[&<>"']/g, c => ({
      "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
    })[c]);
  }
  render() {
    if (!this.config || !this._hass) return;
    const c = this.config;
    const goals = this._state(c.goals_entity);
    const assists = this._state(c.assists_entity);
    const scorer = this._state(c.scorer_entity);
    const matches = this._state(c.matches_entity);
    const minutes = this._state(c.minutes_entity);
    const assistAttrs = this._attrs(c.assists_entity);
    const updated = this._attrs(c.goals_entity).last_updated;
    const stamp = updated ? new Date(updated).toLocaleString("de-DE", {
      day:"2-digit", month:"2-digit", hour:"2-digit", minute:"2-digit"
    }) : "Daten werden geladen";
    const assistNote = assistAttrs.assists_coverage ||
      "Assists werden quellenübergreifend geprüft.";
    this.innerHTML = `
      <ha-card><style>
      .fp{padding:16px;border-radius:22px;color:var(--primary-text-color);
        background:radial-gradient(circle at 8% 0%,rgba(80,190,150,.22),transparent 42%),
        linear-gradient(135deg,rgba(255,255,255,.13),rgba(255,255,255,.035));
        border:1px solid rgba(255,255,255,.2);
        box-shadow:inset 0 1px 0 rgba(255,255,255,.22),0 8px 28px rgba(0,0,0,.12);
        backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
      .top{display:flex;justify-content:space-between;align-items:center;gap:8px;
        font-size:10px;letter-spacing:.8px;opacity:.76}
      .pill{padding:5px 9px;border-radius:20px;background:rgba(70,190,130,.16);
        color:var(--success-color,#40c98a);font-weight:700}
      .profile{display:flex;align-items:stretch;gap:14px;margin:14px 0 10px;min-width:0}
      .photo,.placeholder{width:112px;height:142px;flex:0 0 112px;object-fit:cover;
        object-position:center top;border-radius:16px;background:rgba(255,255,255,.1)}
      .placeholder{display:grid;place-items:center;font-size:38px}
      .details{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:9px}
      .name{font-size:21px;font-weight:760;line-height:1.12}
      .club{margin-top:4px;opacity:.72;font-size:12px}
      .stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 12px}
      .stat{min-width:0;padding:7px 8px;border-radius:12px;
        background:rgba(255,255,255,.075);border:1px solid rgba(255,255,255,.085)}
      .label{font-size:9px;line-height:1.25;letter-spacing:.45px;opacity:.7}
      .num{margin-top:3px;font-size:25px;line-height:1.05;font-weight:780;
        font-variant-numeric:tabular-nums;white-space:nowrap}
      .foot{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;
        font-size:11px;opacity:.72}
      .note{font-size:10px;line-height:1.4;opacity:.62;margin-top:8px}
      .source{font-size:10px;opacity:.48;margin-top:8px}
      @media(max-width:360px){
        .fp{padding:12px}.profile{gap:9px}
        .photo,.placeholder{width:88px;height:124px;flex-basis:88px}
        .name{font-size:18px}.num{font-size:22px}.stats{gap:6px}
        .stat{padding:6px}
      }
      </style><div class="fp">
        <div class="top"><span class="pill">${this._safe(c.competition)}</span><span>SAISON ${this._safe(c.season)}</span></div>
        <div class="profile">
          ${c.photo ? `<img class="photo" src="${this._safe(c.photo)}" alt="${this._safe(c.name)}" loading="lazy">` : `<div class="placeholder" aria-label="Kein Spielerfoto hinterlegt">⚽</div>`}
          <div class="details">
            <div><div class="name">${this._safe(c.name)}</div><div class="club">${this._safe(c.club)}</div></div>
            <div class="stats">
              <div class="stat"><div class="label">⚽ TORE</div><div class="num">${this._safe(goals)}</div></div>
              <div class="stat"><div class="label">🅰 VORLAGEN*</div><div class="num">${this._safe(assists)}</div></div>
              <div class="stat"><div class="label">EINSÄTZE</div><div class="num">${this._safe(matches)}</div></div>
              <div class="stat"><div class="label">SCORERPUNKTE*</div><div class="num">${this._safe(scorer)}</div></div>
            </div>
          </div>
        </div>
        <div class="foot"><span>Spielminuten: <strong>${minutes === "–" ? "–" : this._safe(minutes)+"′"}</strong></span><span>* mindestens</span></div>
        <div class="note">${this._safe(assistNote)}</div>
        <div class="source">Letztes Update: ${this._safe(stamp)} · RWE-Portal + Assist-Rankings</div>
      </div></ha-card>`;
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
