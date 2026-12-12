/* Uppdragscentralen – dashboardkort. Samma stil som Rymdbasen, kompakt. Utan byggsteg. */

const SVG = (inner, extra = "") =>
  `<svg width="34" height="34" viewBox="0 0 36 36" fill="none" stroke="#0E1233" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${inner}</svg>`;

const ICONS = {
  star: SVG('<polygon points="18,5 22,14 32,15 24.5,21.5 27,31 18,26 9,31 11.5,21.5 4,15 14,14" fill="#FFD23F"/>'),
  dishwasher: SVG('<rect x="4" y="4" width="28" height="28" rx="5" fill="#fff"/><path d="M4 12h28"/><circle cx="10" cy="8" r="1.3" fill="#0E1233"/><circle cx="18" cy="22" r="6.5" fill="#BFE9FF"/>'),
  laundry: SVG('<rect x="5" y="4" width="26" height="28" rx="4" fill="#fff"/><circle cx="18" cy="20" r="8" fill="#BFE9FF"/><circle cx="10" cy="9" r="1.3" fill="#0E1233"/><path d="M14 20q4-4 8 0"/>'),
  trash: SVG('<path d="M7 9h22M13 9V5h10v4M10 9l1.5 22h13L26 9" fill="#fff"/>'),
  plant: SVG('<path d="M18 31V18M18 18c0-6 3-9 9-9 0 6-3 9-9 9zM18 23c0-4-2-7-8-7 0 4 2 7 8 7z" fill="#7FE0C3"/>'),
  dog: SVG('<circle cx="9" cy="16" r="3" fill="#fff"/><circle cx="15" cy="9" r="3" fill="#fff"/><circle cx="22" cy="9" r="3" fill="#fff"/><circle cx="28" cy="16" r="3" fill="#fff"/><path d="M12 29c0-6 3-9 6-9s6 3 6 9c0 1.5-1.5 2.5-3 2.5-2 0-2-1.5-3-1.5s-1 1.5-3 1.5c-1.5 0-3-1-3-2.5z" fill="#fff"/>'),
  vacuum: SVG('<circle cx="14" cy="25" r="6" fill="#fff"/><path d="M20 25h9M26 25L18 6l-4-2" /><path d="M10 31h8"/>'),
  bed: SVG('<path d="M4 28V10M4 22h28v6M32 22v-5a5 5 0 0 0-5-5H14v10" fill="#fff"/><circle cx="9" cy="17" r="3" fill="#fff"/>'),
  table: SVG('<path d="M5 12h26M9 12v18M27 12v18M13 12l2-6h6l2 6" fill="#fff"/>'),
  snow: SVG('<path d="M18 4v28M6 11l24 14M6 25l24-14" /><circle cx="18" cy="18" r="3" fill="#BFE9FF"/>'),
  bolt: SVG('<path d="M20 3L8 20h9l-2 13 13-18h-9z" fill="#FFD23F"/>'),
};
const icon = (key) => ICONS[key] || ICONS.star;

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const COIN = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="#FFD23F"/><polygon points="12,5 14,10 19.5,10.5 15.3,14 16.7,19.5 12,16.5 7.3,19.5 8.7,14 4.5,10.5 10,10" fill="#0E1233"/></svg>`;
const CHECK = `<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#0E1233" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`;

function timeLeft(iso, nowIso) {
  if (!iso) return "";
  const ms = new Date(iso) - new Date(nowIso || Date.now());
  if (ms <= 0) return "";
  const min = Math.round(ms / 60000);
  return min >= 120 ? `${Math.round(min / 60)} tim kvar` : `${min} min kvar`;
}

const CSS = `
:host{display:block}
*{box-sizing:border-box}
ha-card{display:block;position:relative;overflow:hidden;background:#0E1233;color:#fff;font-family:ui-rounded,"Nunito","Segoe UI",system-ui,sans-serif;border-radius:24px;border:1px solid #3A45A8}
.sky{position:absolute;inset:0;pointer-events:none}
.sky i{position:absolute;border-radius:50%;background:#fff;animation:twinkle var(--d) var(--w) ease-in-out infinite}
.in{position:relative;padding:14px;display:flex;flex-direction:column;gap:10px}
button{font:inherit;cursor:pointer;border:0;color:inherit}
button:active{transform:translateY(2px)}
h2,p{margin:0}
.top{display:flex;align-items:center;gap:10px;cursor:pointer}
.lvl{width:42px;height:42px;flex:none;border-radius:50%;border:3px solid #3DF2C0;background:#1A2060;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:19px}
.who{flex:1;min-width:0}.who b{font-size:16px;line-height:1.1;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.xp{margin-top:5px;height:6px;border-radius:3px;background:#2A3280;overflow:hidden}.xp div{height:100%;background:#3DF2C0;border-radius:3px;transition:width 1.2s ease-out}
.small{font-size:11px;font-weight:700;color:#B9C2FF}
.coin{display:flex;align-items:center;gap:5px;background:#1A2060;border:1px solid #3A45A8;border-radius:999px;padding:4px 12px 4px 6px;font-weight:800;font-size:19px;color:#FFD23F}
.coin svg{width:22px;height:22px}
.goal{display:flex;flex-direction:column;gap:4px}
.gbar{position:relative;height:10px;border-radius:5px;background:#2A3280}
.gbar div{height:100%;border-radius:5px;background:linear-gradient(90deg,#3DF2C0,#FFD23F);transition:width 1.2s ease-out}
.gbar svg{position:absolute;top:-10px;transform:translateX(-50%);width:30px;height:20px;transition:left 1.2s ease-out}
.signal{display:flex;gap:12px;align-items:center;border:2px solid var(--b);background:var(--bg);border-radius:20px;padding:10px}
.radar{position:relative;width:64px;height:64px;flex:none;display:flex;align-items:center;justify-content:center}
.radar i{position:absolute;inset:0;border-radius:50%;border:2px solid #3DF2C0;animation:ping 2s infinite}
.radar i:nth-child(2){animation-delay:.65s}.radar i:nth-child(3){animation-delay:1.3s}
.disc{position:relative;width:42px;height:42px;border-radius:50%;background:var(--disc,#fff);display:flex;align-items:center;justify-content:center}
.disc svg{width:26px;height:26px}
.sig-body{flex:1;min-width:0;display:flex;flex-direction:column;gap:3px}
.label{font-weight:800;font-size:10px;letter-spacing:.1em;color:#3DF2C0}
.sig-body h2{font-size:17px;line-height:1.1}
.sub{font-weight:700;font-size:12px;line-height:1.25;color:#E1E8FF}
.act{display:flex;align-items:center;gap:8px;margin-top:2px}
.chip{flex:none;background:#FFD23F;color:#0E1233;border-radius:9px;padding:3px 8px;font-weight:800;font-size:14px}
.btn{flex:1;min-height:40px;border-radius:11px;font-weight:800;font-size:15px;color:#0E1233;background:#3DF2C0;box-shadow:0 3px 0 #1F9C7C;padding:0 12px}
.btn.y{background:#FFD23F;box-shadow:0 3px 0 #B8941A}
.btn.r{background:#FF5DA2;box-shadow:0 3px 0 #B83A74}
.btn.g{background:transparent;border:2px solid #fff;color:#fff;box-shadow:none}
.btn.s{flex:none;min-height:34px;font-size:13px;padding:0 12px}
.item,.p-row{display:flex;align-items:center;gap:10px;background:#151A4E;border-radius:14px;padding:6px 10px}
.item .ico{width:34px;height:34px;flex:none;border-radius:50%;background:#D9DCEF;display:flex;align-items:center;justify-content:center}.item .ico svg{width:22px;height:22px}
.t{flex:1;min-width:0}.t b{display:block;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pts{font-weight:800;font-size:15px;color:#FFD23F}
h2.sec{font-size:13px;color:#B9C2FF}
.empty{text-align:center;color:#B9C2FF;font-weight:700;font-size:13px;padding:8px}
.foot{align-self:flex-end;background:transparent;color:#B9C2FF;font-weight:800;font-size:12px;padding:2px 4px}
.toast{position:absolute;left:50%;bottom:10px;transform:translateX(-50%);background:#FF5DA2;color:#0E1233;font-weight:800;font-size:13px;padding:8px 14px;border-radius:12px;z-index:5;max-width:90%}
#fx{position:absolute;inset:0;pointer-events:none;z-index:4;overflow:hidden}
#fx i{position:absolute;top:30%;animation:fall var(--dur) var(--delay) ease-in forwards}
#fx .big{position:absolute;left:0;right:0;top:30%;text-align:center;font-weight:800;font-size:44px;color:#FFD23F;text-shadow:0 3px 0 #0E1233;animation:rise 2s ease-out forwards}
.flame{transform-origin:10px 14px;animation:flame .16s infinite alternate}
@keyframes ping{0%{transform:scale(.45);opacity:.9}100%{transform:scale(1.15);opacity:0}}
@keyframes twinkle{0%,100%{opacity:.2}50%{opacity:1}}
@keyframes flame{from{transform:scaleX(.6)}to{transform:scaleX(1.3)}}
@keyframes fall{0%{transform:translateY(0) rotate(0);opacity:1}100%{transform:translateY(300px) rotate(600deg);opacity:0}}
@keyframes rise{0%{transform:translateY(20px) scale(.6);opacity:0}25%{transform:translateY(0) scale(1.15);opacity:1}100%{transform:translateY(-60px) scale(1);opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01ms!important;animation-iteration-count:1!important;transition:none!important}}
`;


const TINY_ROCKET = `<svg viewBox="0 0 44 28" aria-hidden="true"><path class="flame" d="M10 14L0 9q4 5 0 10z" fill="#FFD23F"/><path d="M12 6L7 1h10l2 5zM12 22l-5 5h10l2-5z" fill="#FF5DA2"/><path d="M10 6h18q12 2 14 8-2 6-14 8H10q-4-8 0-16z" fill="#fff" stroke="#0E1233" stroke-width="1.5"/><circle cx="28" cy="14" r="4" fill="#5B8CFF"/></svg>`;

class UppdragCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._state = null;
    this._config = {};
    this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card><div class="sky"></div><div class="in" id="app"></div><div id="fx"></div></ha-card>`;
    const sky = this.shadowRoot.querySelector(".sky");
    for (let i = 0; i < 18; i++) {
      const s = document.createElement("i");
      const size = 1 + (i % 3);
      s.style.cssText = `left:${(i * 97 + 13) % 100}%;top:${(i * 53 + 29) % 100}%;width:${size}px;height:${size}px;--d:${2 + (i % 5) * 0.7}s;--w:${((i * 13) % 20) / 10}s`;
      sky.appendChild(s);
    }
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
  }

  static getStubConfig() { return { type: "custom:uppdrag-card" }; }

  static async getConfigElement() {
    return document.createElement("uppdrag-card-editor");
  }

  setConfig(config) {
    const view = config.view || "auto";
    if (!["auto", "kid", "parent"].includes(view)) throw new Error("view måste vara auto, kid eller parent");
    this._config = { view, max_rows: 3, show_goal: true, show_family: false, ...config };
    this._render();
  }

  getCardSize() { return 5; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._start();
  }

  connectedCallback() { if (this._hass && !this._unsub && !this._starting) this._start(); }

  disconnectedCallback() {
    if (this._unsub) { this._unsub(); this._unsub = null; }
    clearInterval(this._timer);
    this._starting = false;
  }

  async _start() {
    this._starting = true;
    await this._load();
    try {
      const unsub = await this._hass.connection.subscribeMessage((ev) => this._onEvent(ev), { type: "uppdrag/subscribe" });
      if (this._starting) this._unsub = unsub; else unsub();
    } catch (err) { /* kortet fungerar ändå, med omladdning varje minut */ }
    clearInterval(this._timer);
    this._timer = setInterval(() => this._load(), 60000);
  }

  async _load() {
    if (!this._hass) return;
    try {
      this._state = await this._hass.callWS({ type: "uppdrag/state" });
      this._error = null;
    } catch (err) {
      this._error = err && err.code === "not_ready" ? "Uppdragscentralen är inte konfigurerad än" : (err && err.message) || "Kunde inte ladda uppdrag";
    }
    this._render();
  }

  _onEvent(ev) {
    if (ev.event === "approved" && this._state && ev.kid_id === this._state.me.id) this._celebrate(ev.points);
    this._load();
  }

  _toast(message) {
    const root = this.shadowRoot.querySelector("ha-card");
    const old = root.querySelector(".toast");
    if (old) old.remove();
    const el = document.createElement("div");
    el.className = "toast";
    el.setAttribute("role", "status");
    el.textContent = message;
    root.appendChild(el);
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => el.remove(), 4000);
  }

  _celebrate(points) {
    const fx = this.shadowRoot.getElementById("fx");
    const colors = ["#3DF2C0", "#FFD23F", "#FF5DA2", "#5B8CFF", "#fff"];
    let html = "";
    for (let i = 0; i < 24; i++) {
      const size = 5 + (i % 3) * 2;
      html += `<i style="left:${(i * 47) % 100}%;width:${size}px;height:${size}px;background:${colors[i % 5]};border-radius:${i % 2 ? "2px" : "50%"};--dur:${1.4 + (i % 4) * 0.3}s;--delay:${((i * 41) % 100) / 250}s"></i>`;
    }
    fx.innerHTML = `${html}<div class="big">+${esc(points)}</div>`;
    setTimeout(() => { fx.innerHTML = ""; }, 3000);
  }

  async _svc(service, data) {
    try {
      await this._hass.callService("uppdrag", service, data);
    } catch (err) {
      this._toast((err && err.message) || "Något gick fel");
    }
    await this._load();
  }

  _open() {
    history.pushState(null, "", "/uppdrag");
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  _onClick(e) {
    const el = e.target.closest("[data-act]");
    if (!el) return;
    const { act, id, kid } = el.dataset;
    if (act === "claim") this._svc("claim_quest", { quest_id: id });
    else if (act === "complete") this._svc("complete_quest", { quest_id: id });
    else if (act === "approve") this._svc("approve_quest", { quest_id: id });
    else if (act === "reject") {
      const reason = window.prompt("Vad behöver göras bättre? (valfritt)");
      if (reason !== null) this._svc("reject_quest", { quest_id: id, reason });
    } else if (act === "payout") {
      const k = this._state.kids.find((x) => x.id === kid);
      if (k && window.confirm(`Betala ut ${k.balance} poäng till ${k.name}?`)) this._svc("payout", { kid });
    } else if (act === "open") this._open();
  }

  _render() {
    const app = this.shadowRoot.getElementById("app");
    const s = this._state;
    if (!s) {
      app.innerHTML = `<p class="empty">${esc(this._error || "Laddar rymdbasen …")}</p>`;
      return;
    }
    const me = s.me;
    if (!me.player && !me.parent) {
      app.innerHTML = `<p class="empty">Du är inte med i Uppdragscentralen än. Be en förälder lägga till dig.</p>`;
      return;
    }
    let view = this._config.view;
    if (view === "auto") view = me.player ? "kid" : "parent";
    if ((view === "kid" && !me.player) || (view === "parent" && !me.parent)) view = me.player ? "kid" : "parent";
    const parts = [];
    if (this._config.title) parts.push(`<h2 class="sec">${esc(this._config.title)}</h2>`);
    if (view === "kid") {
      parts.push(this._kid(s));
      // Förälder som också är barn får godkännandena under barnvyn
      if (me.parent && this._config.view === "auto" && s.quests.some((q) => q.state === "waiting")) parts.push(this._waiting(s));
    } else {
      parts.push(this._waiting(s), this._kids(s));
    }
    parts.push(`<button class="foot" data-act="open">Öppna hela Rymdbasen ›</button>`);
    app.innerHTML = parts.join("");
    const xp = app.querySelector("#xpbar");
    if (xp) requestAnimationFrame(() => requestAnimationFrame(() => { xp.style.width = `${xp.dataset.p}%`; }));
    const g = app.querySelector("#gbar");
    if (g) requestAnimationFrame(() => requestAnimationFrame(() => {
      const p = Number(g.dataset.p);
      g.firstElementChild.style.width = `${p * 100}%`;
      g.querySelector("svg").style.left = `${p * 100}%`;
    }));
  }

  _kid(s) {
    const k = s.kids.find((x) => x.id === s.me.id) || { name: s.me.name, balance: 0, level: 1, rank: "Rymdkadett", xp_into: 0, xp_need: 25, goal: null };
    const xpP = k.xp_need ? Math.round((k.xp_into / k.xp_need) * 100) : 0;
    const goal = k.goal;
    const gp = goal ? Math.min(1, k.balance / goal.target) : 0;
    const quests = s.quests.filter((q) => (q.state === "open" && q.can_claim) || q.claimed_by);
    const rank = (q) => (q.mine && q.state === "claimed" ? 0 : q.mine && q.state === "waiting" ? 1 : q.can_claim ? 2 : 9);
    const main = [...quests].filter((q) => rank(q) < 9).sort((a, b) => rank(a) - rank(b))[0];
    const rest = quests.filter((q) => q !== main).slice(0, Math.max(0, this._config.max_rows));
    const goalHtml = goal && this._config.show_goal
      ? `<div class="goal"><div class="row-h" style="display:flex;justify-content:space-between"><span class="small">Mål: ${esc(goal.title)}</span><span class="small">${k.balance} / ${goal.target}</span></div>
         <div class="gbar" id="gbar" data-p="${gp}"><div style="width:0"></div>${TINY_ROCKET.replace("<svg ", '<svg style="left:0" ')}</div></div>`
      : "";
    return `<div class="top" data-act="open"><div class="lvl" aria-label="Nivå ${k.level}">${k.level}</div>
        <div class="who"><b>${esc(k.name)} · ${esc(k.rank)}</b><div class="xp"><div id="xpbar" data-p="${xpP}" style="width:0"></div></div>
        <div class="small">${k.xp_into} / ${k.xp_need} XP${k.streak ? ` · ${k.streak} dagar i rad` : ""}</div></div>
        <div class="coin" aria-label="${k.balance} poäng">${COIN}${k.balance}</div></div>
      ${goalHtml}
      ${main ? this._signal(main, s.now) : `<div class="signal" style="--bg:#1A2060;--b:#3A45A8"><div class="radar"><i></i><i></i><i></i><div class="disc">${icon("star")}</div></div><div class="sig-body"><div class="label">RYMDBASEN LYSSNAR</div><h2>Inga signaler just nu</h2></div></div>`}
      ${rest.map((q) => this._row(q)).join("")}`;
  }

  _signal(q, now) {
    const left = timeLeft(q.expires_at, now);
    let label, bg, border, disc, sub, button, ico = icon(q.icon), radar = "";
    if (q.state === "open") {
      label = "INKOMMANDE SIGNAL"; bg = "#1A2060"; border = "#3DF2C0"; disc = "#fff";
      sub = `${q.description || "Först till kvarn!"}${left ? ` · ${left}` : ""}`;
      button = `<button class="btn" data-act="claim" data-id="${esc(q.id)}">Ta uppdraget</button>`;
      radar = "<i></i><i></i><i></i>";
    } else if (q.state === "claimed") {
      label = "UPPDRAG PÅGÅR"; bg = "#2B3FB8"; border = "#9DB4FF"; disc = "#fff";
      sub = q.reject_count && q.note ? `Inte godkänt än: ${q.note}` : q.has_verify ? "Rymdbasen märker själv när du är klar." : "Tryck när du är klar.";
      button = `<button class="btn y" data-act="complete" data-id="${esc(q.id)}">Slutfört</button>`;
    } else {
      label = "VÄNTAR PÅ GODKÄNNANDE"; bg = "#4A3AA8"; border = "#B28CFF"; disc = "#B28CFF";
      sub = "Mamma eller pappa har fått en notis.";
      button = "";
    }
    return `<div class="signal" aria-live="polite" style="--bg:${bg};--b:${border}"><div class="radar">${radar}<div class="disc" style="--disc:${disc}">${ico}</div></div>
      <div class="sig-body"><div class="label">${label}</div><h2>${esc(q.title)}</h2><p class="sub">${esc(sub)}</p>
      <div class="act"><div class="chip">+${q.points}</div>${button}</div></div></div>`;
  }

  _row(q) {
    let meta, button = "";
    if (q.state === "open") { meta = q.description || "Först till kvarn!"; button = `<button class="btn s" data-act="claim" data-id="${esc(q.id)}">Ta</button>`; }
    else if (q.mine && q.state === "claimed") { meta = "Du har uppdraget"; button = `<button class="btn y s" data-act="complete" data-id="${esc(q.id)}">Klart</button>`; }
    else if (q.mine) meta = "Väntar på godkännande";
    else meta = `${q.claimed_by_name || "Någon"} har uppdraget`;
    return `<div class="item"><div class="ico">${icon(q.icon)}</div><div class="t"><b>${esc(q.title)}</b><span class="small">${esc(meta)}</span></div><span class="pts">+${q.points}</span>${button}</div>`;
  }

  _waiting(s) {
    const waiting = s.quests.filter((q) => q.state === "waiting");
    return `<h2 class="sec">Väntar på godkännande (${waiting.length})</h2>
      ${waiting.length ? waiting.map((q) => `<div class="p-row"><div class="t"><b>${esc(q.title)}</b><span class="small">${esc(q.claimed_by_name)} · +${q.points}${q.has_verify ? (q.verified_early ? " · sensorn såg det före" : " · ej bekräftat av sensor") : ""}</span></div>
        <button class="btn s" data-act="approve" data-id="${esc(q.id)}">Godkänn</button><button class="btn r s" data-act="reject" data-id="${esc(q.id)}">Nej</button></div>`).join("") : `<p class="empty">Inget väntar på dig.</p>`}`;
  }

  _kids(s) {
    if (!s.kids.length) return "";
    return `<h2 class="sec">Spelare</h2>${s.kids.map((k) => `<div class="p-row"><div class="t"><b>${esc(k.name)} · nivå ${k.level}</b><span class="small">Saldo ${k.balance} poäng${k.goal ? ` · mål ${esc(k.goal.title)} (${k.goal.target})` : ""}</span></div>
      <button class="btn s" data-act="payout" data-kid="${esc(k.id)}">Betala ut</button></div>`).join("")}`;
  }
}

const EDITOR_LABELS = {
  title: "Rubrik (valfri)",
  view: "Vy",
  max_rows: "Antal extra uppdrag",
  show_goal: "Visa målraketen",
};
const EDITOR_HELPERS = {
  view: "Automatiskt visar barnvy för barn och föräldravy för föräldrar.",
  max_rows: "Hur många uppdrag som visas under det viktigaste.",
};

class UppdragCardEditor extends HTMLElement {
  constructor() {
    super();
    this._config = { type: "custom:uppdrag-card" };
    this._form = null;
  }

  setConfig(config) {
    this._config = { view: "auto", max_rows: 3, show_goal: true, ...config };
    this._update();
  }

  set hass(hass) {
    this._hass = hass;
    this._update();
  }

  connectedCallback() { this._update(); }

  _schema() {
    return [
      { name: "title", selector: { text: {} } },
      {
        name: "view",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "auto", label: "Automatiskt (efter inloggad användare)" },
              { value: "kid", label: "Alltid barnvy" },
              { value: "parent", label: "Alltid föräldravy" },
            ],
          },
        },
      },
      { name: "max_rows", selector: { number: { min: 0, max: 10, step: 1, mode: "box" } } },
      { name: "show_goal", selector: { boolean: {} } },
    ];
  }

  _update() {
    if (!this.isConnected) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (schema) => EDITOR_LABELS[schema.name] || schema.name;
      this._form.computeHelper = (schema) => EDITOR_HELPERS[schema.name] || "";
      this._form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const value = { ...this._config, ...ev.detail.value };
        // Standardvärden hålls utanför YAML:en så konfigen förblir kort.
        if (value.view === "auto") delete value.view;
        if (value.max_rows === 3 || value.max_rows === undefined || value.max_rows === "") delete value.max_rows;
        if (value.show_goal === true) delete value.show_goal;
        if (!value.title) delete value.title;
        this._config = value;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: value }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = this._schema();
    this._form.data = { view: "auto", max_rows: 3, show_goal: true, ...this._config };
  }
}

if (!customElements.get("uppdrag-card-editor")) customElements.define("uppdrag-card-editor", UppdragCardEditor);

if (!customElements.get("uppdrag-card")) customElements.define("uppdrag-card", UppdragCard);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "uppdrag-card")) {
  window.customCards.push({
    type: "uppdrag-card",
    name: "Uppdragscentralen",
    description: "Barnens uppdrag, poäng och mål. Visar barnvy eller föräldravy beroende på vem som är inloggad.",
    preview: false,
  });
}
