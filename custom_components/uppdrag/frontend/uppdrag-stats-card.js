/* Uppdragscentralen – statistikkort. Samma stil som Rymdbasen. Utan byggsteg, helt lokalt. */

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const DAYS = ["Mån", "Tis", "Ons", "Tors", "Fre", "Lör", "Sön"];

function fmtDuration(seconds) {
  if (seconds === null || seconds === undefined) return "–";
  if (seconds < 90) return "under 2 min";
  const min = Math.round(seconds / 60);
  if (min < 60) return `${min} min`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  return m ? `${h} tim ${m} min` : `${h} tim`;
}

function isoWeek(dateStr) {
  const d = new Date(`${dateStr}T00:00:00Z`);
  const day = d.getUTCDay() || 7;
  d.setUTCDate(d.getUTCDate() + 4 - day);
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  return Math.ceil(((d - yearStart) / 86400000 + 1) / 7);
}

const CSS = `
:host{display:block}
*{box-sizing:border-box}
ha-card{display:block;background:#0E1233;color:#fff;border:1px solid #3A45A8;border-radius:24px;overflow:hidden;font-family:ui-rounded,"Nunito","Segoe UI",system-ui,sans-serif}
.in{padding:14px;display:flex;flex-direction:column;gap:12px}
:host([embedded]) ha-card{background:transparent;border:0}
:host([embedded]) .in{padding:0}
h2,h3,p{margin:0}
h2{font-size:18px}
h3{font-size:14px;color:#B9C2FF}
.small{font-size:12px;font-weight:700;color:#B9C2FF}
.chips{display:flex;gap:6px;flex-wrap:wrap}
.chip{border:1px solid #3A45A8;background:#1A2060;color:#fff;border-radius:999px;padding:5px 12px;font:inherit;font-weight:800;font-size:12px;cursor:pointer}
.chip.on{background:#3DF2C0;color:#0E1233;border-color:#3DF2C0}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.tile{background:#1A2060;border:1px solid #3A45A8;border-radius:16px;padding:10px;text-align:center}
.tile b{display:block;font-size:22px;color:#FFD23F}
.sec{background:#151A4E;border-radius:18px;padding:12px;display:flex;flex-direction:column;gap:10px}
.q{display:flex;flex-direction:column;gap:6px;padding-bottom:10px;border-bottom:1px solid #2A3280}
.q:last-child{border:0;padding-bottom:0}
.qh{display:flex;justify-content:space-between;gap:8px;align-items:baseline}
.qh b{font-size:15px;overflow-wrap:anywhere}
.qh span{font-weight:800;color:#FFD23F;white-space:nowrap}
.split{display:flex;height:10px;border-radius:6px;overflow:hidden;background:#2A3280}
.split i{display:block;min-width:4px}
.legend{display:flex;gap:4px 12px;flex-wrap:wrap}
.legend span{font-size:12px;font-weight:700;color:#DDE2FF}
.legend u{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;text-decoration:none}
.kid{display:flex;flex-direction:column;gap:6px;padding-bottom:10px;border-bottom:1px solid #2A3280}
.kid:last-child{border:0;padding-bottom:0}
.kh{display:flex;justify-content:space-between;align-items:baseline}
.kh b{font-size:15px}
.fav{display:flex;gap:6px;flex-wrap:wrap}
.fav span{background:#2A3280;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:800}
.cols{display:flex;align-items:flex-end;gap:6px;height:96px}
.col{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:4px;height:100%;min-width:0}
.col .bar{width:100%;display:flex;flex-direction:column-reverse;border-radius:6px 6px 0 0;overflow:hidden;background:transparent;min-height:2px}
.col .bar i{display:block;width:100%}
.col .bar.single{background:#5B8CFF}
.col em{font-style:normal;font-size:11px;font-weight:800;color:#B9C2FF}
.col .n{font-size:11px;font-weight:800;color:#fff}
.empty{text-align:center;padding:18px 8px;color:#B9C2FF;font-weight:700}
`;

const LABELS = {
  title: "Rubrik (valfri)",
  rows: "Antal uppdrag i listan",
  show_quests: "Visa uppdragen",
  show_kids: "Visa personerna",
  show_weekdays: "Visa veckodagar",
  show_weeks: "Visa senaste veckorna",
};

class UppdragStatsCard extends HTMLElement {
  static getStubConfig() { return { type: "custom:uppdrag-stats-card" }; }

  static async getConfigElement() {
    return document.createElement("uppdrag-stats-card-editor");
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = { rows: 6, show_quests: true, show_kids: true, show_weekdays: true, show_weeks: true };
    this._stats = null;
    this._kid = null;
    this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card><div class="in" id="app"></div></ha-card>`;
    this.shadowRoot.addEventListener("click", (e) => {
      const chip = e.target.closest("[data-kid]");
      if (!chip) return;
      this._kid = chip.dataset.kid || null;
      this._load();
    });
  }

  setConfig(config) {
    this._config = { rows: 6, show_quests: true, show_kids: true, show_weekdays: true, show_weeks: true, ...config };
    if (this._config.embedded) this.setAttribute("embedded", "");
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._load();
      this._timer = setInterval(() => this._load(), 120000);
    }
  }

  disconnectedCallback() { clearInterval(this._timer); this._timer = null; }
  connectedCallback() {
    if (this._hass && !this._timer) this._timer = setInterval(() => this._load(), 120000);
  }

  getCardSize() { return 8; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  refresh() { return this._load(); }

  async _load() {
    if (!this._hass) return;
    try {
      const msg = { type: "uppdrag/stats" };
      if (this._kid) msg.kid = this._kid;
      this._stats = await this._hass.callWS(msg);
      this._error = null;
    } catch (err) {
      this._error = err.message || "Kunde inte ladda statistiken";
    }
    this._render();
  }

  _render() {
    const app = this.shadowRoot.getElementById("app");
    const s = this._stats;
    if (!s) {
      app.innerHTML = `<p class="empty">${esc(this._error || "Laddar statistik …")}</p>`;
      return;
    }
    const c = this._config;
    const color = (kid) => s.colors?.[kid] || "#5B8CFF";
    const name = (kid) => s.names?.[kid] || "Någon";
    const chips = s.players?.length
      ? `<div class="chips"><button class="chip ${this._kid ? "" : "on"}" data-kid="">Alla</button>${s.players
          .map((p) => `<button class="chip ${this._kid === p.id ? "on" : ""}" data-kid="${esc(p.id)}">${esc(p.name)}</button>`)
          .join("")}</div>`
      : "";
    const title = c.title ? `<h2>${esc(c.title)}</h2>` : c.embedded ? "" : `<h2>Statistik</h2>`;
    if (!s.total) {
      app.innerHTML = `${title}${chips}<p class="empty">Inga avklarade uppdrag än. Statistiken fylls på när uppdrag godkänns.</p>`;
      return;
    }
    const since = s.since ? new Date(s.since).toLocaleDateString("sv-SE", { day: "numeric", month: "short" }) : "";
    const tiles = `<div class="tiles"><div class="tile"><b>${s.total}</b><span class="small">uppdrag klara</span></div>
      <div class="tile"><b>${s.points}</b><span class="small">poäng</span></div>
      <div class="tile"><b>${since || "–"}</b><span class="small">sedan</span></div></div>`;
    const showNames = s.scope === "all";
    const parts = [title, chips, tiles];

    if (c.show_quests) {
      const rows = s.quests.slice(0, Math.max(1, Number(c.rows) || 6)).map((q) => {
        const total = q.per_kid.reduce((n, r) => n + r.count, 0) || 1;
        const split = showNames
          ? `<div class="split">${q.per_kid.map((r) => `<i style="width:${(r.count / total) * 100}%;background:${esc(color(r.kid))}"></i>`).join("")}</div>
             <div class="legend">${q.per_kid.map((r) => `<span><u style="background:${esc(color(r.kid))}"></u>${esc(name(r.kid))} ${r.count} st${r.avg_seconds != null ? ` · ${fmtDuration(r.avg_seconds)}` : ""}</span>`).join("")}</div>`
          : "";
        const fastest = q.best_seconds != null ? `Snabbast ${fmtDuration(q.best_seconds)}${showNames && q.best_name ? ` (${esc(q.best_name)})` : ""}` : "";
        const react = q.avg_reaction_seconds != null ? `Tas efter ${fmtDuration(q.avg_reaction_seconds)}` : "";
        const facts = [q.avg_seconds != null ? `Tar i snitt ${fmtDuration(q.avg_seconds)}` : "Ingen tid sparad", fastest, react].filter(Boolean).join(" · ");
        return `<div class="q"><div class="qh"><b>${esc(q.title)}</b><span>${q.count} ggr</span></div><div class="small">${facts}</div>${split}</div>`;
      });
      parts.push(`<div class="sec"><h3>Uppdragen</h3>${rows.join("")}</div>`);
    }

    if (c.show_kids && showNames) {
      const kids = s.kids.map((k) => {
        const fav = k.favorites.map((f) => `<span>${esc(f.title)} ${f.count}</span>`).join("");
        const react = k.avg_reaction_seconds != null ? ` · tar uppdrag efter ${fmtDuration(k.avg_reaction_seconds)}` : "";
        return `<div class="kid"><div class="kh"><b style="color:${esc(color(k.kid))}">${esc(name(k.kid))}</b><span class="small">${k.count} uppdrag · ${k.points} p</span></div>
          <div class="small">${k.active_days} aktiva dagar${react}</div><div class="fav">${fav}</div></div>`;
      });
      parts.push(`<div class="sec"><h3>Vem gör vad</h3>${kids.join("")}</div>`);
    } else if (c.show_kids && s.kids[0]) {
      const k = s.kids[0];
      const fav = k.favorites.map((f) => `<span>${esc(f.title)} ${f.count}</span>`).join("");
      parts.push(`<div class="sec"><h3>Dina favoriter</h3><div class="fav">${fav}</div><div class="small">${k.active_days} aktiva dagar${k.avg_reaction_seconds != null ? ` · du tar uppdrag efter ${fmtDuration(k.avg_reaction_seconds)}` : ""}</div></div>`);
    }

    if (c.show_weekdays) {
      const max = Math.max(1, ...s.weekday);
      parts.push(`<div class="sec"><h3>Veckodagar</h3><div class="cols">${s.weekday
        .map((n, i) => `<div class="col"><span class="n">${n || ""}</span><div class="bar single" style="height:${(n / max) * 70}%"></div><em>${DAYS[i]}</em></div>`)
        .join("")}</div></div>`);
    }

    if (c.show_weeks) {
      const kids = Object.keys(s.weeks.per_kid);
      const totals = s.weeks.starts.map((_, i) => kids.reduce((n, k) => n + s.weeks.per_kid[k][i], 0));
      const max = Math.max(1, ...totals);
      parts.push(`<div class="sec"><h3>Senaste ${s.weeks.starts.length} veckorna</h3><div class="cols">${s.weeks.starts
        .map((start, i) => {
          const stack = kids
            .filter((k) => s.weeks.per_kid[k][i])
            .map((k) => `<i style="height:${(s.weeks.per_kid[k][i] / max) * 100}%;background:${esc(showNames ? color(k) : "#5B8CFF")}"></i>`)
            .join("");
          return `<div class="col"><span class="n">${totals[i] || ""}</span><div class="bar" style="height:${(totals[i] / max) * 70}%">${stack}</div><em>v${isoWeek(start)}</em></div>`;
        })
        .join("")}</div></div>`);
    }
    app.innerHTML = parts.join("");
  }
}

class UppdragStatsCardEditor extends HTMLElement {
  constructor() {
    super();
    this._config = { type: "custom:uppdrag-stats-card" };
    this._form = null;
  }

  setConfig(config) { this._config = { ...config }; this._update(); }
  set hass(hass) { this._hass = hass; this._update(); }
  connectedCallback() { this._update(); }

  _update() {
    if (!this.isConnected) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (schema) => LABELS[schema.name] || schema.name;
      this._form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const value = { ...this._config, ...ev.detail.value };
        if (value.rows === 6 || value.rows === undefined || value.rows === "") delete value.rows;
        for (const key of ["show_quests", "show_kids", "show_weekdays", "show_weeks"]) if (value[key] === true) delete value[key];
        if (!value.title) delete value.title;
        this._config = value;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: value }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = [
      { name: "title", selector: { text: {} } },
      { name: "rows", selector: { number: { min: 1, max: 30, step: 1, mode: "box" } } },
      { name: "show_quests", selector: { boolean: {} } },
      { name: "show_kids", selector: { boolean: {} } },
      { name: "show_weekdays", selector: { boolean: {} } },
      { name: "show_weeks", selector: { boolean: {} } },
    ];
    this._form.data = { rows: 6, show_quests: true, show_kids: true, show_weekdays: true, show_weeks: true, ...this._config };
  }
}

if (!customElements.get("uppdrag-stats-card-editor")) customElements.define("uppdrag-stats-card-editor", UppdragStatsCardEditor);
if (!customElements.get("uppdrag-stats-card")) customElements.define("uppdrag-stats-card", UppdragStatsCard);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "uppdrag-stats-card")) {
  window.customCards.push({
    type: "uppdrag-stats-card",
    name: "Uppdragscentralen – statistik",
    description: "Hur lång tid uppdragen tar, vem som gör vad och hur det ser ut vecka för vecka. Barn ser sina egna siffror, föräldrar ser allt.",
    preview: false,
  });
}
