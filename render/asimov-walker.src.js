/*! <asimov-walker> · L://Asimov camina · DEMO guía DOM-aware (Hark · #OSW LAB)
 * Overlay que guía, nunca toca: pointer-events:none, no hace click, no envía nada.
 * Sprites renderizados (three.js + urdf-loader) del modelo Asimov 1 25-DOF © Menlo Research,
 * sin modificar · CERN-OHL-S-2.0 · github.com/menloresearch/asimov-1
 * API: walkTo(target) point(target) wave() nod() say(text,lang) tour(steps) stop() describe(el)
 * window.ASIMOV_WALKER = primer <asimov-walker> en la página. Sin dependencias.
 */
(() => {
"use strict";
const ATLAS = "data:image/png;base64,__ATLAS_B64__";
const MAP = __ATLAS_MAP__;               // frames: name -> [x,y,w,h,ox,oy]; feet = bottom edge, ox = left edge vs body root
const F = MAP.frames;
const WALK = ["walk0","walk1","walk2","walk3","walk4","walk5","walk6","walk7","walk8","walk9"];
const LABEL = {
  es: "DEMO · solo guía · tú haces cada toque",
  en: "DEMO · guide only · you make every tap",
  pt: "DEMO · só guia · você faz cada toque"
};
const VOICE = {es:"es-MX", en:"en-US", pt:"pt-BR"};
const RM = typeof matchMedia === "function" ? matchMedia("(prefers-reduced-motion: reduce)") : {matches:false};
const sleep = ms => new Promise(r => setTimeout(r, ms));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

const CSS = `
:host{position:fixed;inset:0;pointer-events:none!important;z-index:2147483000;overflow:hidden;contain:strict;
  font:14px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif}
*{pointer-events:none!important;box-sizing:border-box}
.bot{position:absolute;left:0;top:0;will-change:transform;transition:opacity .18s}
.bot.fade{opacity:0}
.fig{position:absolute;left:0;top:0;transform-origin:0 0}
.s{position:absolute;background-image:var(--atlas);background-repeat:no-repeat}
.st{filter:brightness(0);opacity:var(--aw-stack-o,.1)}
.main{filter:var(--aw-glow,drop-shadow(0 1px 0 rgba(0,0,0,.25)))}
.floor{position:absolute;left:-26px;top:-5px;width:52px;height:10px;border-radius:50%;
  background:radial-gradient(closest-side,var(--aw-floor,rgba(0,0,0,.28)),transparent)}
.ring{position:absolute;border:2px solid var(--aw-ring,#00f3ff);border-radius:12px;opacity:0;
  box-shadow:0 0 0 4px var(--aw-ring-soft,rgba(0,243,255,.18)),0 0 18px var(--aw-ring-soft,rgba(0,243,255,.25));
  transition:opacity .2s}
.ring.on{opacity:1;animation:pulse 1.6s ease-in-out infinite}
@keyframes pulse{50%{box-shadow:0 0 0 8px var(--aw-ring-soft,rgba(0,243,255,.12)),0 0 26px var(--aw-ring-soft,rgba(0,243,255,.3))}}
.bub{position:absolute;max-width:min(290px,82vw);background:var(--aw-bub-bg,#fffaf0);color:var(--aw-bub-ink,#151515);
  border:1px solid var(--aw-bub-bd,#151515);border-radius:14px;padding:8px 11px 7px;opacity:0;transform:translateY(4px);
  transition:opacity .18s,transform .18s;box-shadow:3px 3px 0 var(--aw-bub-bd,#151515)}
.bub.on{opacity:1;transform:none}
.bub .t{display:block;font-size:15px}
.bub .rc{display:block;margin-top:5px;font:10.5px/1.3 ui-monospace,Menlo,monospace;opacity:.72;word-break:break-all}
.bub .lb{display:block;margin-top:3px;font:600 10.5px ui-monospace,Menlo,monospace;color:var(--aw-warn,#8a5a00)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
@media (prefers-reduced-motion: reduce){.ring.on{animation:none}.bub{transition:none}}
`;

class AsimovWalker extends HTMLElement {
  constructor(){
    super();
    const r = this.attachShadow({mode:"open"});
    r.innerHTML = `<style>${CSS}</style>
      <div class="ring" part="ring"></div>
      <div class="bot" part="bot"><div class="floor"></div><div class="fig">
        <div class="s st" style="--aw-stack-o:.05"></div><div class="s st" style="--aw-stack-o:.08"></div><div class="s st" style="--aw-stack-o:.12"></div>
        <div class="s main"></div></div></div>
      <div class="bub" part="bubble"><span class="t"></span><span class="rc"></span><span class="lb"></span></div>
      <div class="sr" role="status" aria-live="polite"></div>`;
    this.style.setProperty("--atlas", `url(${ATLAS})`);
    this.$ = s => r.querySelector(s);
    this.bot = this.$(".bot"); this.fig = this.$(".fig"); this.layers = [...r.querySelectorAll(".s")];
    this.ring = this.$(".ring"); this.bub = this.$(".bub"); this.sr = this.$(".sr");
    this.x = 0; this.y = 0; this.face = 1; this.frame = "idle0";
    this.lang = "es"; this.voice = false; this.speed = 120; this.receipts = [];
    this.token = 0; this.target = null; this.busy = false; this.idleT = null;
    this._sy = 0; this._sx = 0;
  }
  connectedCallback(){
    this.lang = (this.getAttribute("lang") || document.documentElement.lang || "es").slice(0,2);
    if (!LABEL[this.lang]) this.lang = "es";
    this.sc = this._scale();
    const start = this.getAttribute("start") || "right";
    this.x = start === "left" ? 46 : innerWidth - 46; this.y = innerHeight - 14;
    this.face = start === "left" ? 1 : -1;
    this._sy = scrollY; this._sx = scrollX;
    this._onScroll = () => { const dy = this._sy - scrollY, dx = this._sx - scrollX; this._sy = scrollY; this._sx = scrollX;
      if (this.walking) { this.x = this.wx - scrollX; this.y = this.wy - scrollY; this._place(); } else { this.y += dy; this.x += dx; this._place(); } this._ringUpdate(); this._bubPlace(); };
    this._onResize = () => { this.sc = this._scale(); this.x = clamp(this.x, 30, innerWidth - 30); this.y = clamp(this.y, 40, innerHeight - 6); this._place(); this._ringUpdate(); this._bubPlace(); };
    addEventListener("scroll", this._onScroll, {passive:true});
    addEventListener("resize", this._onResize);
    this.show("idle0"); this._idle();
    if (!window.ASIMOV_WALKER) window.ASIMOV_WALKER = this;
  }
  disconnectedCallback(){ removeEventListener("scroll", this._onScroll); removeEventListener("resize", this._onResize); this.stop(); }
  _scale(){ const a = parseFloat(this.getAttribute("scale")); if (a > 0) return a;
    return innerWidth < 520 ? 0.68 : innerWidth < 1000 ? 0.76 : 0.85; }
  get reduced(){ return RM.matches; }

  /* ---------- drawing (pixel stacking: 3 offset dark layers + sprite) ---------- */
  show(name, dir){
    const f = F[name]; if (!f) return; this.frame = name; if (dir) this.face = dir;
    const [x, y, w, h, ox] = f;
    const off = [[9,6],[6,4],[3,2],[0,0]];
    this.layers.forEach((el, i) => {
      const st = el.style; st.left = (ox + off[i][0]*this.face) + "px"; st.top = (-h + off[i][1]) + "px";
      st.width = w + "px"; st.height = h + "px"; st.backgroundPosition = (-x) + "px " + (-y) + "px";
    });
    this.fig.style.transform = `scale(${this.face*this.sc},${this.sc})`;
    this._place();
  }
  _place(){ this.bot.style.transform = `translate(${Math.round(this.x)}px,${Math.round(this.y)}px)`; this._bubPlace(); }
  get height(){ return 174 * this.sc; }

  /* ---------- helpers ---------- */
  _el(t){ if (!t) return null; if (t instanceof Element) return t; try { return document.querySelector(t); } catch(e){ return null; } }
  describe(t){
    const el = this._el(t); if (!el) return "";
    const a = el.getAttribute("aria-label") || el.getAttribute("title") || "";
    if (a) return a.trim();
    const lb = el.getAttribute("aria-labelledby"); if (lb) { const l = document.getElementById(lb); if (l) return l.textContent.trim().replace(/\s+/g," ").slice(0,120); }
    return (el.innerText || el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 120);
  }
  _tid(el){ if (!el) return "page"; if (el.id) return "#" + el.id;
    const t = el.tagName.toLowerCase(), c = (el.className && typeof el.className === "string") ? "." + el.className.trim().split(/\s+/)[0] : "";
    return t + c + "[" + this.describe(el).slice(0, 24) + "]"; }
  stop(){ this.token++; this.walking = false; this.busy = false; if (this.voice && window.speechSynthesis) speechSynthesis.cancel(); }
  _alive(tk){ return tk === this.token; }
  async _play(frames, ms, tk, dir){ for (const n of frames){ if (!this._alive(tk)) return false; this.show(n, dir); await sleep(ms); } return this._alive(tk); }
  _idle(){
    clearTimeout(this.idleT);
    if (this.reduced) return;
    const seq = ["idle0","idle1","idle0","idle2"]; let i = 0;
    const step = () => { if (!this.busy && this.frame.startsWith("idle")) { this.show(seq[i++ % 4]); } this.idleT = setTimeout(step, 700); };
    this.idleT = setTimeout(step, 700);
  }
  async _settleScroll(el){                               // returns the scrollY the page is heading to
    const r = el.getBoundingClientRect();
    const room = this.height + 24;                       // keep the robot's head on screen too
    if (r.top >= room && r.bottom <= innerHeight - 16) return scrollY;
    const max = Math.max(0, document.documentElement.scrollHeight - innerHeight);
    const want = clamp(Math.round(scrollY + r.top + r.height/2 - innerHeight*0.55), 0, max);
    if (Math.abs(want - scrollY) < 2) return scrollY;
    scrollTo({top: want, behavior: this.reduced ? "auto" : "smooth"});
    await sleep(this.reduced ? 30 : 160);
    return want;
  }

  /* ---------- verbs ---------- */
  async walkTo(target, opt = {}){
    const el = this._el(target); if (!el) return false;
    const tk = opt._tk || (++this.token); this.busy = true;
    // work in document coordinates so a scroll during the walk can't throw it off
    const sx0 = scrollX, sy0 = scrollY;
    let rx = this.x + sx0, ry = this.y + sy0;
    const sy = await this._settleScroll(el); if (!this._alive(tk)) return false;
    rx = this.x + scrollX; ry = this.y + scrollY;
    const r = el.getBoundingClientRect(), hw = 40 * this.sc, h = this.height;
    const docTop = r.top + scrollY, docBottom = r.bottom + scrollY, L = r.left + scrollX, R = r.right + scrollX;
    // where to stand: outside the element if the viewport has room, else on its own bottom-right corner
    let x, side;
    if (r.right + 10 + 2*hw <= innerWidth) { x = r.right + 10 + hw; side = -1; }
    else if (r.left - 10 - 2*hw >= 0) { x = r.left - 10 - hw; side = 1; }
    else { x = r.right - hw - 4; side = -1; }
    x = clamp(x, hw, innerWidth - hw) + scrollX;
    const y = clamp(docBottom - sy, h + 8, innerHeight - 6) + sy;      // feet on the bottom edge, head on screen
    // robot would be off screen at the final scroll: enter from the nearest side edge at the destination height
    const vy = ry - sy;
    if (vy < 0 || vy - h > innerHeight || this.x < -40 || this.x > innerWidth + 40) {
      rx = (x - scrollX < innerWidth/2 ? -hw : innerWidth + hw) + scrollX; ry = y;
    }
    this.target = el; this._ringUpdate();
    const dx = x - rx, dy = y - ry, dist = Math.hypot(dx, dy), dir = dx >= 0 ? 1 : -1;
    const toView = () => { this.x = this.wx - scrollX; this.y = this.wy - scrollY; this._place(); this._ringUpdate(); };
    if (this.reduced || opt.teleport) {           // reduced motion: fade, move, fade in
      this.bot.classList.add("fade"); await sleep(180);
      this.wx = x; this.wy = y; toView(); this.show("idle0", side); this.bot.classList.remove("fade"); await sleep(180);
      this.busy = false; return this._alive(tk);
    }
    this.wx = rx; this.wy = ry; toView();
    if (dist > 6) {
      this.walking = true;
      if (!await this._play(["turn1","turn0"], 90, tk, dir)) { this.walking = false; return false; }
      const sp = Math.max(this.speed, dist / 3.2);  // ~120 px/s, capped at ~3.2 s per leg
      const t0 = performance.now(), T = dist / sp * 1000, stride = 110 * this.sc;
      await new Promise(res => {
        const loop = now => {
          if (!this._alive(tk)) return res();
          const k = Math.min(1, (now - t0) / T), d = k * dist;
          this.wx = rx + dx * k; this.wy = ry + dy * k; toView();
          this.show(WALK[Math.floor(d / stride * 10) % 10], dir);
          if (k < 1) requestAnimationFrame(loop); else res();
        };
        requestAnimationFrame(loop);
      });
      if (!this._alive(tk)) { this.walking = false; return false; }
      // let a smooth scroll finish while turning to face the page
      for (let i = 0; i < 30 && Math.abs(scrollY - sy) > 2; i++) { toView(); await sleep(40); }
      const ok = await this._play(["turn0","turn1"], 90, tk, side);
      toView(); this.walking = false; if (!ok) return false;
    }
    this._sx = scrollX; this._sy = scrollY;
    this.show("idle0", side); this.busy = false; this._idle();
    return true;
  }
  async point(target, opt = {}){
    const el = this._el(target); if (!el) return false;
    const tk = opt._tk || (++this.token);
    const r = el.getBoundingClientRect(), cx = r.left + r.width/2, cy = r.top + r.height/2;
    const sh = this.y - 0.8 * this.height, dir = cx >= this.x ? 1 : -1, dyv = cy - sh;
    const v = dyv < -0.45*this.height ? "point_up" : dyv > 0.55*this.height ? "point_down" : "point_fwd";
    this.target = el; this._ringUpdate(); this.busy = true;
    this.show(v, dir);
    return v;
  }
  async wave(){ const tk = ++this.token; this.busy = true;
    if (this.reduced) { this.show("wave1"); await sleep(1000); }
    else await this._play(["wave0","wave1","wave2","wave1","wave0","wave1","wave2","wave3"], 170, tk, 1);
    if (this._alive(tk)) { this.busy = false; this.show("idle0"); this._idle(); } }
  async nod(){ const tk = ++this.token; this.busy = true;
    if (this.reduced) { this.show("nod0"); await sleep(600); }
    else await this._play(["nod0","nod1","nod0","nod1","idle0"], 230, tk);
    if (this._alive(tk)) { this.busy = false; this.show("idle0"); this._idle(); } }

  async receipt(target, text){
    const rec = {target: target ? this._tid(target) : "page", text: String(text||""), time: new Date().toISOString()};
    let hex = "";
    try { const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(JSON.stringify(rec)));
      hex = [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join(""); }
    catch(e){ hex = "sin-crypto"; }
    rec.sha256 = hex; this.receipts.push(rec);
    this.dispatchEvent(new CustomEvent("asimov-receipt", {detail: rec, bubbles: true, composed: true}));
    return rec;
  }
  async say(text, lang){
    lang = (lang || this.lang || "es").slice(0,2); if (!LABEL[lang]) lang = "es";
    const t = String(text || this.describe(this.target) || "").trim();
    const rec = await this.receipt(this.target, t);
    this.$(".t").textContent = t;
    this.$(".rc").textContent = "⛓ sha-256 " + rec.sha256.slice(0, 16) + "…";
    this.$(".lb").textContent = LABEL[lang];
    this.sr.textContent = t;
    this.bub.classList.add("on"); this._bubPlace();
    if (this.voice && window.speechSynthesis && window.SpeechSynthesisUtterance) {
      try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.lang = VOICE[lang]; u.rate = 1; speechSynthesis.speak(u); } catch(e){}
    }
    return rec;
  }
  hush(){ this.bub.classList.remove("on"); }
  unring(){ this.target = null; this.ring.classList.remove("on"); }
  _bubPlace(){
    if (!this.bub.classList.contains("on")) return;
    const bw = this.bub.offsetWidth, bh = this.bub.offsetHeight;
    let left = clamp(this.x - bw/2, 8, innerWidth - bw - 8);
    let top = this.y - this.height - bh - 10;
    if (top < 8) top = clamp(this.y + 8, 8, innerHeight - bh - 8);
    this.bub.style.left = left + "px"; this.bub.style.top = top + "px";
  }
  _ringUpdate(){
    const el = this.target;
    if (!el || !el.isConnected) { this.ring.classList.remove("on"); return; }
    const r = el.getBoundingClientRect(), p = 5;
    Object.assign(this.ring.style, {left: (r.left - p) + "px", top: (r.top - p) + "px", width: (r.width + 2*p) + "px", height: (r.height + 2*p) + "px"});
    this.ring.classList.add("on");
  }
  async tour(steps = [], opt = {}){
    const tk = ++this.token;
    for (const s of steps){
      if (!this._alive(tk)) return false;
      const el = this._el(s.target);
      if (!el) continue;
      this.hush();
      if (!await this.walkTo(el, {_tk: tk})) return false;
      this.busy = true;
      await this.point(el, {_tk: tk});
      const t = s.text || this.describe(el);
      await this.say(t, s.lang || opt.lang);
      await sleep(Math.max(2600, t.length * 58));
      if (!this._alive(tk)) return false;
      if (opt.onStep) try { opt.onStep(s); } catch(e){}
    }
    if (this._alive(tk)) { this.busy = false; this.show("idle0"); this._idle(); await this.nod(); }
    return true;
  }
}
if (!customElements.get("asimov-walker")) customElements.define("asimov-walker", AsimovWalker);
})();
