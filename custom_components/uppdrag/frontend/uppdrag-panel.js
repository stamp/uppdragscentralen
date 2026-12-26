/* Uppdragscentralen – Rymdbasen. Web component utan byggsteg, helt lokal (inga externa typsnitt). */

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

const CSS = `
:host{display:block;min-height:100vh;background:#0E1233;color:#fff;font-family:ui-rounded,"Nunito","Segoe UI",system-ui,sans-serif;position:relative;overflow-x:hidden}
*{box-sizing:border-box}
button{font:inherit;cursor:pointer;border:0;color:inherit}
button:active{transform:translateY(3px)}
h1,h2,h3,p{margin:0}
.sky{position:fixed;inset:0;pointer-events:none;z-index:0}
.sky i{position:absolute;border-radius:50%;background:#fff;animation:twinkle var(--d) var(--w) ease-in-out infinite}
.wrap{position:relative;z-index:1;max-width:480px;margin:0 auto;padding:20px 16px 48px;display:flex;flex-direction:column;gap:14px}
.wrap.parent{max-width:720px}
.menu{display:none;position:absolute;left:8px;top:8px;z-index:3;width:44px;height:44px;border-radius:50%;background:#1A2060;align-items:center;justify-content:center}
.menu.show{display:flex}
.top{display:flex;align-items:center;gap:12px}
.lvl{width:52px;height:52px;flex:none;border-radius:50%;border:3px solid #3DF2C0;background:#1A2060;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:24px}
.who{flex:1;min-width:0}
.who b{font-size:19px;line-height:1.1;display:block}
.xp{margin-top:6px;height:8px;border-radius:4px;background:#2A3280;overflow:hidden}
.xp div{height:100%;background:#3DF2C0;border-radius:4px;transition:width 1.4s ease-out}
.small{font-size:12px;font-weight:700;color:#B9C2FF}
.coin{display:flex;align-items:center;gap:6px;background:#1A2060;border:1px solid #3A45A8;border-radius:999px;padding:6px 14px 6px 8px;font-weight:800;font-size:22px;color:#FFD23F}
.coin svg{width:26px;height:26px}
.card{background:#1A2060;border:1px solid #3A45A8;border-radius:24px;padding:14px}
.row-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.row-h h2{font-size:17px}
.track{position:relative;height:76px;margin-top:6px}
.earth,.moon{position:absolute;top:16px;width:44px;height:44px;border-radius:50%}
.earth{left:0;background:radial-gradient(circle at 35% 35%,#7FD0FF,#2B6BDB 70%);box-shadow:inset -6px -4px 0 rgba(14,18,51,.35)}
.moon{right:0;background:#D9DCEF;box-shadow:inset -6px -4px 0 rgba(14,18,51,.3)}
.moon:before,.moon:after{content:"";position:absolute;border-radius:50%;background:#B3B8D6}
.moon:before{left:9px;top:10px;width:9px;height:9px}.moon:after{left:25px;top:24px;width:12px;height:12px}
.dash{position:absolute;left:52px;right:52px;top:37px;border-top:2px dashed #5B6AD0}
#rocket{position:absolute;top:24px;transition:left 1.6s cubic-bezier(.5,0,.2,1)}
#rocket svg{display:block;animation:hover 1.3s ease-in-out infinite}
.flame{transform-origin:10px 14px;animation:flame .16s infinite alternate}
.signal{display:flex;gap:14px;align-items:center;border:2px solid var(--b);background:var(--bg);border-radius:24px;padding:14px;transition:background .5s}
.radar{position:relative;width:92px;height:92px;flex:none;display:flex;align-items:center;justify-content:center}
.radar i{position:absolute;inset:0;border-radius:50%;border:2px solid #3DF2C0;animation:ping 2s infinite}
.radar i:nth-child(2){animation-delay:.65s}.radar i:nth-child(3){animation-delay:1.3s}
.disc{position:relative;width:58px;height:58px;border-radius:50%;background:var(--disc,#fff);display:flex;align-items:center;justify-content:center}
.sig-body{flex:1;min-width:0;display:flex;flex-direction:column;gap:5px}
.label{font-weight:800;font-size:11px;letter-spacing:.1em;color:#3DF2C0}
.sig-body h2{font-size:21px;line-height:1.1}
.sub{font-weight:700;font-size:13px;line-height:1.3;color:#E1E8FF}
.act{display:flex;align-items:center;gap:8px;margin-top:3px}
.chip{flex:none;background:#FFD23F;color:#0E1233;border-radius:10px;padding:5px 9px;font-weight:800;font-size:16px}
.btn{flex:1;min-height:46px;border-radius:12px;font-weight:800;font-size:16px;color:#0E1233;background:#3DF2C0;box-shadow:0 4px 0 #1F9C7C;padding:0 12px}
.btn.y{background:#FFD23F;box-shadow:0 4px 0 #B8941A}
.btn.g{background:transparent;border:2px solid #fff;color:#fff;box-shadow:none}
.btn.r{background:#FF5DA2;box-shadow:0 4px 0 #B83A74}
.btn.s{flex:none;min-height:38px;font-size:14px;padding:0 14px}
h2.sec{font-size:16px;color:#B9C2FF;margin-top:4px}
.item{display:flex;align-items:center;gap:12px;background:#151A4E;border-radius:16px;padding:8px 12px}
.item .ico{width:40px;height:40px;flex:none;border-radius:50%;background:#D9DCEF;display:flex;align-items:center;justify-content:center}
.item .ico svg{width:26px;height:26px;filter:invert(0)}
.item{display:grid;grid-template-columns:40px minmax(0,1fr) auto;column-gap:12px;row-gap:8px;align-content:center;align-items:center;min-height:104px;box-sizing:border-box}
.item .t{min-width:0}
.item .t b{display:block;font-size:16px}
.item .t b,.item .t .small{display:block;overflow-wrap:anywhere}
.btns{grid-column:2/4;display:flex;gap:8px}.btns .btn{flex:1}
.pts{font-weight:800;font-size:18px;color:#FFD23F}
.bar{display:flex;height:14px;border-radius:7px;overflow:hidden;background:#2A3280;gap:2px;margin:8px 0}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-weight:800;font-size:12px;color:#E1E8FF}
.legend span{display:flex;align-items:center;gap:5px}.legend u{width:10px;height:10px;border-radius:50%;display:inline-block}
.empty{text-align:center;color:#B9C2FF;font-weight:700;padding:18px 8px}
.nav{display:flex;gap:6px;justify-content:flex-end;flex-wrap:wrap}
.nav button{background:#1A2060;border:1px solid #3A45A8;border-radius:999px;padding:6px 14px;font-weight:800;font-size:13px}
.nav button.on{background:#3DF2C0;border-color:#3DF2C0;color:#0E1233}
.p-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#151A4E;border-radius:16px;padding:10px 12px}
.p-row .t{flex:1;min-width:140px}.p-row .t b{display:block}
.dot{width:14px;height:14px;border-radius:50%;flex:none}
form{display:grid;gap:8px;grid-template-columns:1fr 1fr}
form .full{grid-column:1/-1}
label{font-weight:800;font-size:12px;color:#B9C2FF;display:flex;flex-direction:column;gap:4px}
input,select{font:inherit;font-weight:700;background:#0E1233;color:#fff;border:1px solid #3A45A8;border-radius:10px;padding:10px;min-height:42px;width:100%}
.checks{display:flex;gap:10px;flex-wrap:wrap}.checks label{flex-direction:row;align-items:center;color:#fff;font-size:14px}.checks input{width:auto;min-height:0}
.toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:#FF5DA2;color:#0E1233;font-weight:800;padding:12px 18px;border-radius:14px;z-index:5;max-width:90vw;animation:pop .3s}
#fx{position:fixed;inset:0;pointer-events:none;z-index:4;overflow:hidden}
#fx i{position:absolute;top:30%;animation:fall var(--dur) var(--delay) ease-in forwards}
#fx .big{position:absolute;left:0;right:0;top:34%;text-align:center;font-weight:800;font-size:64px;color:#FFD23F;text-shadow:0 4px 0 #0E1233;animation:rise 2s ease-out forwards}
@keyframes ping{0%{transform:scale(.45);opacity:.9}100%{transform:scale(1.15);opacity:0}}
@keyframes twinkle{0%,100%{opacity:.2}50%{opacity:1}}
@keyframes flame{from{transform:scaleX(.6)}to{transform:scaleX(1.3)}}
@keyframes hover{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
@keyframes pop{0%{transform:translateX(-50%) scale(.6);opacity:0}100%{transform:translateX(-50%) scale(1);opacity:1}}
@keyframes fall{0%{transform:translateY(0) rotate(0);opacity:1}100%{transform:translateY(80vh) rotate(600deg);opacity:0}}
@keyframes rise{0%{transform:translateY(20px) scale(.6);opacity:0}25%{transform:translateY(0) scale(1.15);opacity:1}100%{transform:translateY(-90px) scale(1);opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01ms!important;animation-iteration-count:1!important;transition:none!important}}
`;

const ROCKET = `<svg width="46" height="30" viewBox="0 0 44 28" aria-hidden="true"><path class="flame" d="M10 14L0 9q4 5 0 10z" fill="#FFD23F"/><path d="M12 6L7 1h10l2 5zM12 22l-5 5h10l2-5z" fill="#FF5DA2"/><path d="M10 6h18q12 2 14 8-2 6-14 8H10q-4-8 0-16z" fill="#fff" stroke="#0E1233" stroke-width="1.5"/><circle cx="28" cy="14" r="4" fill="#5B8CFF"/></svg>`;
const COIN = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="#FFD23F"/><polygon points="12,5 14,10 19.5,10.5 15.3,14 16.7,19.5 12,16.5 7.3,19.5 8.7,14 4.5,10.5 10,10" fill="#0E1233"/></svg>`;
const CHECK = `<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#0E1233" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`;

const rocketLeft = (p) => `calc(52px + (100% - 150px) * ${Math.max(0, Math.min(1, p))})`;

function timeLeft(iso, nowIso) {
  if (!iso) return "";
  const ms = new Date(iso) - new Date(nowIso || Date.now());
  if (ms <= 0) return "";
  const min = Math.round(ms / 60000);
  return min >= 120 ? `${Math.round(min / 60)} tim kvar` : `${min} min kvar`;
}

class UppdragPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._state = null;
    this._view = null;
    this._rocketP = 0;
    this._xpP = 0;
    this._pendingRender = false;
    this._toastTimer = null;
    this.shadowRoot.innerHTML = `<style>${CSS}</style><div class="sky"></div><button class="menu" aria-label="Meny"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button><div id="app"></div><div id="fx"></div>`;
    const sky = this.shadowRoot.querySelector(".sky");
    for (let i = 0; i < 40; i++) {
      const s = document.createElement("i");
      const size = 1 + (i % 3);
      s.style.cssText = `left:${(i * 97 + 13) % 100}%;top:${(i * 53 + 29) % 100}%;width:${size}px;height:${size}px;--d:${2 + (i % 5) * 0.7}s;--w:${((i * 13) % 20) / 10}s`;
      sky.appendChild(s);
    }
    this.shadowRoot.querySelector(".menu").addEventListener("click", () =>
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })));
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("submit", (e) => this._onSubmit(e));
    this.shadowRoot.addEventListener("focusout", () => {
      setTimeout(() => {
        if (this._pendingRender && !this._typing()) { this._pendingRender = false; this._render(); }
      }, 50);
    });
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (this._statsEl) this._statsEl.hass = hass;
    if (first) this._start();
  }
  set narrow(value) { this.shadowRoot.querySelector(".menu").classList.toggle("show", !!value); }
  set panel(_v) {}
  set route(_v) {}

  disconnectedCallback() {
    if (this._unsub) { this._unsub(); this._unsub = null; }
    clearInterval(this._timer);
    this._hass = null;
  }

  async _start() {
    await this._load();
    try {
      this._unsub = await this._hass.connection.subscribeMessage((ev) => this._onEvent(ev), { type: "uppdrag/subscribe" });
    } catch (err) { /* panelen fungerar ändå, med omladdning varje minut */ }
    this._timer = setInterval(() => this._load(), 60000);
  }

  async _load() {
    if (!this._hass) return;
    try {
      this._state = await this._hass.callWS({ type: "uppdrag/state" });
      this._error = null;
    } catch (err) {
      this._error = err.message || "Kunde inte ladda uppdrag";
    }
    this._render();
  }

  _onEvent(ev) {
    if (ev.event === "approved" && this._state && ev.kid_id === this._state.me.id) this._celebrate(ev.points);
    if (ev.event === "approved" && this._view === "stats" && this._statsEl) this._statsEl.refresh();
    this._load();
  }

  _typing() {
    const a = this.shadowRoot.activeElement;
    return !!a && (a.tagName === "INPUT" || a.tagName === "SELECT");
  }

  _toast(message) {
    const old = this.shadowRoot.querySelector(".toast");
    if (old) old.remove();
    const el = document.createElement("div");
    el.className = "toast";
    el.setAttribute("role", "status");
    el.textContent = message;
    this.shadowRoot.appendChild(el);
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => el.remove(), 4000);
  }

  _celebrate(points) {
    const fx = this.shadowRoot.getElementById("fx");
    const colors = ["#3DF2C0", "#FFD23F", "#FF5DA2", "#5B8CFF", "#fff"];
    let html = "";
    for (let i = 0; i < 36; i++) {
      const size = 6 + (i % 3) * 3;
      html += `<i style="left:${(i * 47) % 100}%;width:${size}px;height:${size}px;background:${colors[i % 5]};border-radius:${i % 2 ? "2px" : "50%"};--dur:${1.6 + (i % 4) * 0.3}s;--delay:${((i * 41) % 100) / 200}s"></i>`;
    }
    fx.innerHTML = `${html}<div class="big">+${esc(points)}</div>`;
    setTimeout(() => { fx.innerHTML = ""; }, 3200);
  }

  async _svc(service, data) {
    try {
      await this._hass.callService("uppdrag", service, data);
    } catch (err) {
      this._toast(err.message || "Något gick fel");
    }
    await this._load();
  }

  // ------------------------------------------------------------------ events
  _onClick(e) {
    const el = e.target.closest("[data-act]");
    if (!el) return;
    const { act, id, kid, view } = el.dataset;
    if (act === "claim") this._svc("claim_quest", { quest_id: id });
    else if (act === "complete") this._svc("complete_quest", { quest_id: id });
    else if (act === "release") this._svc("release_quest", { quest_id: id });
    else if (act === "approve") this._svc("approve_quest", { quest_id: id });
    else if (act === "reject") {
      const reason = window.prompt("Vad behöver göras bättre? (valfritt)") ?? null;
      if (reason !== null) this._svc("reject_quest", { quest_id: id, reason });
    } else if (act === "cancel") {
      if (window.confirm("Ta bort uppdraget?")) this._svc("cancel_quest", { quest_id: id, reason: "Avbrutet i panelen" });
    } else if (act === "payout") {
      const k = this._state.kids.find((x) => x.id === kid);
      if (!k) return;
      if (k.balance <= 0) { this._toast(`${k.name} har inga poäng att betala ut`); return; }
      const answer = window.prompt(`Hur många poäng ska betalas ut till ${k.name}? (saldo ${k.balance})`, String(k.balance));
      if (answer === null) return;
      const amount = Number.parseInt(answer, 10);
      if (!Number.isInteger(amount) || amount < 1 || amount > k.balance) { this._toast(`Skriv ett tal mellan 1 och ${k.balance}`); return; }
      this._svc("payout", { kid, amount });
    } else if (act === "adjust") {
      const raw = window.prompt("Justera poäng, t.ex. 5 eller -5");
      const points = parseInt(raw, 10);
      if (raw !== null && Number.isFinite(points) && points !== 0) {
        const reason = window.prompt("Anledning (valfritt)") || "";
        this._svc("adjust_points", { kid, points, reason });
      }
    } else if (act === "view") {
      this._view = view || (this._view === "parent" ? "kid" : "parent");
      this._render();
    }
  }

  _onSubmit(e) {
    e.preventDefault();
    const form = e.target;
    const data = new FormData(form);
    if (form.id === "new-quest") {
      const payload = { title: data.get("title"), points: Number(data.get("points")), icon: data.get("icon"), source: "panel" };
      const kids = data.getAll("kids");
      if (kids.length && kids.length < this._state.kids.length) payload.kids = kids;
      const minutes = Number(data.get("minutes"));
      if (minutes > 0) payload.expires_in = { minutes };
      this._svc("create_quest", payload).then(() => form.reset());
    } else if (form.id === "goal") {
      this._svc("set_goal", { owner: data.get("owner"), title: data.get("title"), target: Number(data.get("target")) })
        .then(() => form.reset());
    }
  }

  // ------------------------------------------------------------------ render
  _render() {
    if (this._typing()) { this._pendingRender = true; return; }
    const app = this.shadowRoot.getElementById("app");
    const s = this._state;
    if (!s) {
      app.innerHTML = `<div class="wrap"><p class="empty">${esc(this._error || "Laddar rymdbasen …")}</p></div>`;
      return;
    }
    const me = s.me;
    if (!me.player && !me.parent) {
      app.innerHTML = `<div class="wrap"><p class="empty">Du är inte med i Uppdragscentralen än. Be en förälder lägga till dig under Inställningar.</p></div>`;
      return;
    }
    if (!this._view || (this._view === "kid" && !me.player) || (this._view === "parent" && !me.parent)) {
      this._view = me.player ? "kid" : "parent";
    }
    const tabs = [];
    if (me.player) tabs.push(["kid", "Mina uppdrag"]);
    if (me.parent) tabs.push(["parent", "Admin"]);
    tabs.push(["stats", "Statistik"]);
    const toggle = `<nav class="nav" aria-label="Vy">${tabs
      .map(([key, label]) => `<button data-act="view" data-view="${key}" class="${this._view === key ? "on" : ""}">${label}</button>`)
      .join("")}</nav>`;
    if (this._view === "stats") {
      app.innerHTML = `<div class="wrap">${toggle}<div id="statshost"></div></div>`;
      this._mountStats(app.querySelector("#statshost"));
      return;
    }
    app.innerHTML = this._view === "kid" ? this._kidView(s, toggle) : this._parentView(s, toggle);
    const rocket = app.querySelector("#rocket");
    if (rocket) {
      const target = Number(rocket.dataset.p);
      requestAnimationFrame(() => requestAnimationFrame(() => { rocket.style.left = rocketLeft(target); }));
      this._rocketP = target;
    }
    const xp = app.querySelector("#xpbar");
    if (xp) {
      const target = Number(xp.dataset.p);
      requestAnimationFrame(() => requestAnimationFrame(() => { xp.style.width = `${target}%`; }));
      this._xpP = target;
    }
  }

  _mountStats(host) {
    // Samma komponent som dashboardkortet. Elementet behålls mellan omritningar så att det inte laddar om.
    if (!customElements.get("uppdrag-stats-card")) {
      host.innerHTML = `<p class="empty">Statistikkortet har inte laddats. Ladda om sidan (Ctrl+F5).</p>`;
      return;
    }
    if (!this._statsEl) {
      this._statsEl = document.createElement("uppdrag-stats-card");
      this._statsEl.setConfig({ embedded: true, rows: 30 });
    }
    host.appendChild(this._statsEl);
    this._statsEl.hass = this._hass;
  }

  _kidView(s, toggle) {
    const k = s.kids.find((x) => x.id === s.me.id) || { name: s.me.name, balance: 0, level: 1, rank: "Rymdkadett", xp_into: 0, xp_need: 25, goal: null };
    const xpP = k.xp_need ? Math.round((k.xp_into / k.xp_need) * 100) : 0;
    const goal = k.goal;
    const gp = goal ? Math.min(1, k.balance / goal.target) : 0;
    const quests = s.quests.filter((q) => (q.state === "open" && q.can_claim) || q.claimed_by);
    const rank = (q) => (q.mine && q.state === "claimed" ? 0 : q.mine && q.state === "waiting" ? 1 : q.can_claim ? 2 : 9);
    const list = [...quests].sort((a, b) => rank(a) - rank(b));

    const goalCard = goal
      ? `<section class="card" aria-label="Mål"><div class="row-h"><h2>Mål: ${esc(goal.title)}</h2><span class="small">${k.balance} / ${goal.target}</span></div>
         <div class="track"><div class="earth"></div><div class="dash"></div><div class="moon"></div>
         <div id="rocket" data-p="${gp}" style="left:${rocketLeft(this._rocketP)}">${ROCKET}</div></div>
         <p class="small">${gp >= 1 ? "Målet är nått! Prata med mamma eller pappa." : `${goal.target - k.balance} poäng kvar`}</p></section>`
      : `<section class="card"><p class="small">Inget mål satt än. Be mamma eller pappa sätta ett så startar raketen!</p></section>`;

    const family = s.family
      ? `<section class="card" aria-label="Familjens mål"><div class="row-h"><h2>Familjens mål: ${esc(s.family.title)}</h2><span class="small">${s.family.total} / ${s.family.target}</span></div>
         <div class="bar">${s.family.parts.map((p) => `<div style="width:${Math.min(100, (p.points / s.family.target) * 100)}%;background:${esc(p.color)}"></div>`).join("")}</div>
         <div class="legend">${s.family.parts.map((p) => `<span><u style="background:${esc(p.color)}"></u>${esc(p.name)} ${p.points}</span>`).join("")}<span style="margin-left:auto;color:#B9C2FF">Vi gör det tillsammans</span></div></section>`
      : "";

    return `<div class="wrap">${toggle}
      <header class="top"><div class="lvl" aria-label="Nivå ${k.level}">${k.level}</div>
        <div class="who"><b>${esc(k.name)} · ${esc(k.rank)}</b><div class="xp"><div id="xpbar" data-p="${xpP}" style="width:${this._xpP}%"></div></div>
        <div class="small">${k.xp_into} / ${k.xp_need} XP till nivå ${k.level + 1}${k.streak ? ` · ${k.streak} dagar i rad` : ""}</div></div>
        <div class="coin" aria-label="${k.balance} poäng">${COIN}${k.balance}</div></header>
      ${goalCard}
      ${list.length ? `<h2 class="sec">Uppdrag</h2>${list.map((q) => this._row(q, s.now)).join("")}` : `<section class="signal" style="--bg:#1A2060;--b:#3A45A8"><div class="radar"><i></i><i></i><i></i><div class="disc">${icon("star")}</div></div><div class="sig-body"><div class="label">RYMDBASEN LYSSNAR</div><h2>Inga signaler just nu</h2><p class="sub">Du får en notis när något nytt dyker upp.</p></div></section>`}
      ${family}</div>`;
  }


  _row(q, now) {
    const left = timeLeft(q.expires_at, now);
    let meta, buttons = "";
    if (q.state === "open") {
      meta = `${q.description || "Först till kvarn!"}${left ? ` · ${left}` : ""}`;
      buttons = `<button class="btn s" data-act="claim" data-id="${esc(q.id)}">Ta uppdraget</button>`;
    } else if (q.mine && q.state === "claimed") {
      meta = q.reject_count && q.note ? `Inte godkänt än: ${q.note}` : "Du har uppdraget";
      buttons = `<button class="btn y s" data-act="complete" data-id="${esc(q.id)}">Klart</button><button class="btn g s" data-act="release" data-id="${esc(q.id)}" title="Lämna tillbaka uppdraget" aria-label="Lämna tillbaka uppdraget">Lämna tillbaka</button>`;
    } else if (q.mine) meta = "Väntar på godkännande";
    else meta = `${q.claimed_by_name || "Någon"} har uppdraget`;
    return `<div class="item"><div class="ico">${icon(q.icon)}</div><div class="t"><b>${esc(q.title)}</b><span class="small">${esc(meta)}</span></div><span class="pts">+${q.points}</span>${buttons ? `<div class="btns">${buttons}</div>` : ""}</div>`;
  }

  _parentView(s, toggle) {
    const waiting = s.quests.filter((q) => q.state === "waiting");
    const active = s.quests.filter((q) => q.state !== "waiting");
    const stateName = { open: "Öppet", claimed: "Pågår" };
    const kidOptions = s.kids.map((k) => `<option value="${esc(k.id)}">${esc(k.name)}</option>`).join("");
    const icons = ["star", "dishwasher", "laundry", "trash", "plant", "dog", "vacuum", "bed", "table", "snow", "bolt"];
    const iconNames = { star: "Stjärna", dishwasher: "Diskmaskin", laundry: "Tvätt", trash: "Sopor", plant: "Blommor", dog: "Hund", vacuum: "Dammsugare", bed: "Säng", table: "Bord", snow: "Snö", bolt: "El" };
    const ledger = (s.ledger || []).slice(0, 15);
    return `<div class="wrap parent">${toggle}
      <h1 style="font-size:26px">Admin</h1>
      <h2 class="sec">Väntar på godkännande (${waiting.length})</h2>
      ${waiting.length ? waiting.map((q) => `<div class="p-row"><div class="t"><b>${esc(q.title)}</b><span class="small">${esc(q.claimed_by_name)} · +${q.points}${q.has_verify ? (q.verified_early ? " · sensorn såg det före uppdraget togs" : " · sensorn har inte bekräftat") : ""}</span></div>
          <button class="btn s" data-act="approve" data-id="${esc(q.id)}">Godkänn</button><button class="btn r s" data-act="reject" data-id="${esc(q.id)}">Inte klart</button></div>`).join("") : `<p class="empty">Inget väntar på dig.</p>`}
      <h2 class="sec">Spelare</h2>
      ${s.kids.map((k) => `<div class="p-row"><span class="dot" style="background:${esc(k.color)}"></span><div class="t"><b>${esc(k.name)} · ${esc(k.rank)} (nivå ${k.level})</b><span class="small">Saldo ${k.balance} poäng${k.goal ? ` · mål: ${esc(k.goal.title)} (${k.goal.target})` : ""}${k.streak ? ` · ${k.streak} dagar i rad` : ""}</span></div>
          <button class="btn s" data-act="payout" data-kid="${esc(k.id)}">Betala ut</button><button class="btn g s" data-act="adjust" data-kid="${esc(k.id)}">Justera</button></div>`).join("") || `<p class="empty">Inga barn valda. Lägg till dem under Inställningar &gt; Enheter &amp; tjänster &gt; Uppdragscentralen &gt; Konfigurera.</p>`}
      <h2 class="sec">Aktiva uppdrag (${active.length})</h2>
      ${active.map((q) => `<div class="p-row"><div class="t"><b>${esc(q.title)}</b><span class="small">${stateName[q.state] || q.state}${q.claimed_by_name ? ` · ${esc(q.claimed_by_name)}` : ""} · +${q.points}</span></div><button class="btn g s" data-act="cancel" data-id="${esc(q.id)}">Ta bort</button></div>`).join("") || `<p class="empty">Inga aktiva uppdrag.</p>`}
      <h2 class="sec">Nytt uppdrag</h2>
      <form id="new-quest" class="card">
        <label class="full">Titel<input name="title" required maxlength="60" placeholder="Töm diskmaskinen"></label>
        <label>Poäng<input name="points" type="number" min="1" max="1000" value="10" required></label>
        <label>Ikon<select name="icon">${icons.map((i) => `<option value="${i}">${iconNames[i]}</option>`).join("")}</select></label>
        <label>Öppet i (minuter, valfritt)<input name="minutes" type="number" min="0" placeholder="Tills någon tar det"></label>
        <div class="full"><span class="small">Till (inget valt = alla)</span><div class="checks">${s.kids.map((k) => `<label><input type="checkbox" name="kids" value="${esc(k.id)}">${esc(k.name)}</label>`).join("")}</div></div>
        <button class="btn full" type="submit">Skapa och skicka notis</button>
      </form>
      <h2 class="sec">Sätt mål</h2>
      <form id="goal" class="card">
        <label>Vem<select name="owner"><option value="family">Hela familjen</option>${kidOptions}</select></label>
        <label>Mål<input name="title" required maxlength="40" placeholder="Pizzakväll"></label>
        <label>Poäng<input name="target" type="number" min="1" required></label>
        <button class="btn" type="submit" style="align-self:end">Spara mål</button>
      </form>
      <h2 class="sec">Logg</h2>
      ${ledger.map((e) => `<div class="item"><span class="dot" style="background:${e.delta < 0 ? "#FF5DA2" : "#3DF2C0"}"></span><div class="t"><b>${esc(e.kid_name)}: ${e.delta > 0 ? "+" : ""}${e.delta}</b><span class="small">${esc(e.note || e.kind)} · ${new Date(e.ts).toLocaleString("sv-SE", { dateStyle: "short", timeStyle: "short" })}</span></div></div>`).join("") || `<p class="empty">Ingen historik än.</p>`}
    </div>`;
  }
}

customElements.define("uppdrag-panel", UppdragPanel);
