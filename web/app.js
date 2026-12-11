// 2nd pilot listening experiment: screens, playback, recording. Order logic is in design.js, texts in i18n/, settings in config.js.
(async function () {
  "use strict";
  const CFG = window.P2_CONFIG, Q = new URLSearchParams(location.search);
  const MODE = Q.get("mode") === "lab" ? "lab" : "online", DEBUG = Q.get("debug") === "1";
  const M = Object.assign({}, CFG[MODE]);
  if (Q.get("audiobase")) M.audioBase = Q.get("audiobase");
  if (Q.get("ext")) M.ext = Q.get("ext");
  const MIN = DEBUG ? 1 : CFG.minListenS, KEY = "levelandtiming_session_" + MODE;
  const app = document.getElementById("app");
  let T = {}, design = null, S = null, steps = [], ctx = null, cur = null, locked = false;
  const buffers = new Map(), TAB = Math.random().toString(36).slice(2), LANGS = ["ko", "ja", "en"];
  const store = { get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }, del() { try { localStorage.removeItem(KEY); } catch (e) { /* blocked */ } } };
  // participant code: letters, digits, - and _ only (it goes into a spreadsheet cell and a file name)
  const cleanPid = (v) => String(v || "").normalize("NFKC").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 40);

  const t = (k, v) => (T[k] || k).replace(/\{(\w+)\}/g, (_, x) => (v && v[x] != null ? v[x] : ""));
  // Seat and trial screens are drawn over a full-window picture of the hall seen from the listener's seat
  // (img/seat_{L,C,R}.jpg, rendered offline from the CR3 model, see render/); every other screen is an ordinary card.
  let bg = null;
  const seatPic = (seat) => `img/seat_${seat}.jpg?v=2`;   // v=2: larger PA cabinets (2026-12-04), so that no old picture comes from the browser cache
  // Card screens: blurred hall behind a dark card, with the stage of the session on top.
  const STAGE = { consent: 0, rules: 0, headphones: 0, lrcheck: 0, volume: 0, instructions: 1, quiz: 1, practiceIntro: 2, practiceEnd: 2, seat: 3, trial: 3, break: 3, post: 4, end: 4 };
  const WIDE = { instructions: 1, quiz: 1, post: 1 };
  function stageBar() {
    const st = S && steps && steps[S.idx]; if (!st || !T.stage0) return "";
    const cur = st.type === "trial" && st.practice ? 2 : STAGE[st.type];
    return `<ol class="prog">` + [0, 1, 2, 3, 4].map((k) => `<li class="${k < cur ? "done" : k === cur ? "now" : ""}">${t("stage" + k)}</li>`).join("") + `</ol>`;
  }
  const show = (html) => {
    if (locked) return;
    document.body.classList.remove("immersive"); if (bg) bg.hidden = true;
    const st = S && steps && steps[S.idx];
    app.innerHTML = `${stageBar()}<div class="card${st && WIDE[st.type] ? " wide" : ""}">${html}</div>`; window.scrollTo(0, 0); shownAt = performance.now();
  };
  // The second click of a double click must not land on the screen that the first click opened (e.g. skip the instructions).
  let shownAt = 0;
  document.addEventListener("click", (e) => { if (e.detail > 1 && performance.now() - shownAt < 600) { e.stopPropagation(); e.preventDefault(); } }, true);
  function showIn(seat, html) {
    if (locked) return;
    if (!bg) { bg = document.createElement("div"); bg.id = "hallbg"; document.body.prepend(bg); }
    bg.style.backgroundImage = `url("${seatPic(seat)}")`; bg.dataset.seat = seat; bg.hidden = false;
    document.body.classList.add("immersive");
    app.innerHTML = html; window.scrollTo(0, 0); shownAt = performance.now();
  }
  const preloadPic = (seat) => new Promise((res) => { const im = new Image(); im.onload = im.onerror = res; im.src = seatPic(seat); });
  const $ = (s) => app.querySelector(s);
  const seatName = (s) => t("seat" + s);
  const save = () => { if (locked) return; S.tab = TAB; try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* storage full or blocked: continue without resume */ } };
  // The same session continued in another tab or window (e.g. the page was opened again and "continue" was chosen there): this one stops,
  // otherwise both would record the same trials.
  window.addEventListener("storage", (e) => {
    if (locked || !S || e.key !== KEY || !e.newValue) return;
    let x = null; try { x = JSON.parse(e.newValue); } catch (err) { return; }
    if (!x || !x.session || x.session.session_id !== S.session.session_id || x.tab === TAB) return;
    stop(); window.onbeforeunload = null;
    show(`<div class="mid"><p class="warn">${t("otherTab")}</p></div>`); locked = true;
  });
  const now = () => new Date().toISOString();

  // ---------- audio ----------
  function ac() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      try { ctx = new AC({ sampleRate: 48000 }); } catch (e) { ctx = new AC(); }
      if (S) { S.session.audio_sample_rate = ctx.sampleRate; save(); }
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }
  async function sysvol() {   // macOS output volume from the local lab server; null anywhere else
    try { const r = await fetch("sysvol", { cache: "no-store" }); if (!r.ok) return null; const x = await r.json(); return typeof x.volume === "number" ? (x.muted ? 0 : x.volume) : null; } catch (e) { return null; }
  }
  const url = (kind, file) => `${M.audioBase}/${kind}/${encodeURIComponent(file)}.${M.ext}`;
  const fetchRaw = (kind, file) => fetch(url(kind, file)).then((r) => { if (!r.ok) throw new Error(r.status + " " + url(kind, file)); return r.arrayBuffer(); });
  function load(kind, file) {
    const k = kind + "/" + file;
    if (!buffers.has(k)) {
      const pre = raw.get(k); raw.delete(k);   // fetched ahead in the background (prefetchNext): decoded only now
      const bytes = pre ? pre.then((b) => b || fetchRaw(kind, file)) : fetchRaw(kind, file);
      const p = bytes.then((b) => new Promise((res, rej) => ac().decodeAudioData(b, res, () => rej(new Error("decode " + url(kind, file))))));
      buffers.set(k, p); p.catch(() => buffers.delete(k));
    }
    return buffers.get(k);
  }
  // Background fetch of the next seat block's sounds while the participant is still busy (pilot2-1.2): the first seat from the
  // practice on, the next seat right after a seat block has started. Kept as raw bytes (no decoding) and used by load(); a failed
  // fetch is dropped silently, and the block start still shows the progress bar (with retry) for whatever is missing.
  const raw = new Map(); let prefetched = -1;
  const seatFiles = (i) => {
    const f = [["main", design.references[steps[i].seat]]];
    for (let j = i + 1; j < steps.length && steps[j].type === "trial"; j++) if (!f.some((x) => x[1] === steps[j].file)) f.push(["main", steps[j].file]);
    return f;
  };
  function prefetchNext() {
    let i = S.idx + 1; while (i < steps.length && steps[i].type !== "seat") i++;
    if (i >= steps.length || prefetched === i) return;
    prefetched = i;
    const keep = new Set(seatFiles(i).map(([k, f]) => k + "/" + f));
    for (const k of [...raw.keys()]) if (!keep.has(k)) raw.delete(k);   // bytes of an earlier seat are not needed any more
    const todo = seatFiles(i).filter(([k, f]) => !buffers.has(k + "/" + f) && !raw.has(k + "/" + f));
    const slots = [];
    for (const [k, f] of todo) raw.set(k + "/" + f, new Promise((res) => slots.push(res)));
    let n = 0;
    const worker = async () => {   // three at a time, so the sound of the current trial is not held up
      while (n < todo.length) {
        const j = n++, [k, f] = todo[j];
        try { slots[j](await fetchRaw(k, f)); } catch (e) { slots[j](null); if (raw.has(k + "/" + f)) raw.delete(k + "/" + f); }
      }
    };
    for (let w = 0; w < 3; w++) worker();
  }
  async function preload(list) { // list of [kind, file]; shows progress, offers retry
    for (;;) {
      let done = 0;
      show(`<p>${t("loading")}</p><div class="bar"><i id="pb"></i></div>`);
      try {
        await Promise.all(list.map(([k, f]) => load(k, f).then(() => { done++; const b = $("#pb"); if (b) b.style.width = (100 * done / list.length) + "%"; })));
        return;
      } catch (e) {
        console.error(e);
        show(`<p class="warn">${t("loadError")}</p><p class="small" style="opacity:.6">${String(e && e.message || e).replace(/[<>&]/g, "")}</p><div class="row"><button id="re">${t("retry")}</button></div>`);
        await new Promise((r) => { $("#re").onclick = r; });
      }
    }
  }
  function stop() { if (cur) { const o = cur; cur = null; o.src.onended = null; try { o.src.stop(); } catch (e) { /* already stopped */ } if (o.onstop) o.onstop(); } }
  function play(buf, opt) {
    stop();
    const c = ac(), src = c.createBufferSource(), o = { src, onstop: opt && opt.onstop };
    src.buffer = buf; src.loop = !!(opt && opt.loop); src.connect(c.destination);
    src.onended = () => { if (cur === o) { cur = null; if (o.onstop) o.onstop(true); } };
    src.start(); cur = o; return o;
  }

  // ---------- small UI parts ----------
  // 5-point scale (1 = lowest, 5 = highest): words only at the two ends
  function scale(name, lo, hi) {
    return `<div class="scale" data-name="${name}"><span class="end lo">${lo}</span><div class="dots">` + [1, 2, 3, 4, 5].map((v) =>
      `<label><input type="radio" name="${name}" value="${v}"><span>${v}</span></label>`).join("") + `</div><span class="end hi">${hi}</span></div>`;
  }
  // "질문 1. 방향: 질문문" -> small label + question
  function qtext(s) {
    const m = s.match(/^(.*?)[:：]\s*(.+)$/);
    return m ? `<div class="t"><small>${m[1]}</small>${m[2]}</div>` : `<div class="t">${s}</div>`;
  }
  function bindScales(root, onchange) {
    root.querySelectorAll(".scale input").forEach((el) => el.addEventListener("change", () => {
      el.closest(".scale").querySelectorAll("label").forEach((l) => l.classList.toggle("on", l.contains(el) && el.checked));
      onchange();
    }));
  }
  const val = (name) => { const e = app.querySelector(`input[name="${name}"]:checked`); return e ? Number(e.value) || e.value : null; };
  function planSVG(seat) { // schematic plan: stage at the top, left/right as seen from the audience
    const X = (y) => 110 + y * 13, Y = (x) => 22 + (x + 9) * 12, seats = { L: -4, C: 0, R: 4 };
    let s = `<svg viewBox="0 0 220 262" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif" font-size="10">`;
    s += `<rect x="${X(-7.5)}" y="${Y(-9)}" width="${15 * 13}" height="${18.5 * 12}" fill="#fafbfc" stroke="#9aa0a8"/>`;
    s += `<rect x="${X(-5.5)}" y="${Y(-9)}" width="${11 * 13}" height="${6.8 * 12}" fill="#e9edf5" stroke="#9aa0a8"/><text x="${X(0)}" y="${Y(-8)}" text-anchor="middle" fill="#6b6f76">${t("stage")}</text>`;
    s += `<line x1="${X(seats[seat])}" y1="${Y(7.84)}" x2="${X(0)}" y2="${Y(-4)}" stroke="#1f4fbf" stroke-dasharray="4 3"/>`;
    for (const y of [-5, 5]) s += `<rect x="${X(y) - 5}" y="${Y(-2) - 5}" width="10" height="10" fill="#e67e22" stroke="#333"/>`;
    s += `<text x="${X(-5)}" y="${Y(-2) + 18}" text-anchor="middle" fill="#a04000">${t("speaker")}</text>`;
    s += `<circle cx="${X(0)}" cy="${Y(-4)}" r="6" fill="#1f4fbf" stroke="#333"/><text x="${X(0) + 10}" y="${Y(-4) + 4}" fill="#1f4fbf">${t("singer")}</text>`;
    for (const k of "LCR") s += `<circle cx="${X(seats[k])}" cy="${Y(7.84)}" r="${k === seat ? 7 : 5}" fill="${k === seat ? "#1d1d1f" : "#fff"}" stroke="#333"/>`;
    s += `<text x="${X(seats[seat])}" y="${Y(7.84) + 20}" text-anchor="middle">${t("you")}</text></svg>`;
    return s;
  }

  // ---------- sending ----------
  // One transmission at a time. A transmission counts only when the receiver answers {"ok": true} (the Apps Script answers
  // HTTP 200 with ok:false when writing to the sheet failed), and only the trials that were in it are marked as sent
  // (more may have been recorded while it was on its way). No answer within sendTimeoutS = failed; it is sent again later.
  let queue = Promise.resolve();
  function send(final) { const p = queue.then(() => send1(final)); queue = p.catch(() => false); return p; }
  async function send1(final) {
    if (!M.endpoint || locked) return false;
    const from = S.sent, upto = S.trials.length;
    const body = JSON.stringify({ session: S.session, trials: S.trials.slice(from, upto), first_index: from + 1, final: !!final });
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 1000 * (CFG.sendTimeoutS || 45));
    try {
      // text/plain keeps the request "simple" (no preflight), which a Google Apps Script web app needs
      const r = await fetch(M.endpoint, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body, signal: ctl.signal });
      if (!r.ok) throw new Error(r.status);
      const x = await r.json().catch(() => null);
      if (!x || x.ok !== true) throw new Error("receiver: " + (x && x.error || "no confirmation"));
      S.sent = Math.max(S.sent, upto); save(); return true;
    } catch (e) { console.error("send failed", e); return false; } finally { clearTimeout(timer); }
  }
  function download() {
    const blob = new Blob([JSON.stringify({ session: S.session, trials: S.trials }, null, 1)], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `levelandtiming_${S.session.pid}_${S.session.session_id}.json`; a.click();
  }

  function ethicsVals() {   // contact details, deadline etc. come from config.js (P2_CONFIG.ethics); unset ones show as [TBD]
    const E = CFG.ethics || {}, o = {};
    ["experimenter", "pi", "deadline"].forEach((k) => { o[k] = E[k] ? String(E[k]).replace(/[<>&"]/g, "") : "[TBD]"; });
    return o;
  }
  // ---------- screens ----------
  // "Back" (pilot2-1.4): only on the screens before the practice; each goes to the screen just before it, never to the consent.
  // A screen entered again (forward or back) is done afresh: its stored values are cleared and set again when it is left.
  const BACK_FROM = new Set(["headphones", "lrcheck", "volume", "instructions", "quiz", "practiceIntro"]);
  const BACK_TO = new Set(["rules", "headphones", "lrcheck", "volume", "instructions", "quiz"]);
  const RESET = { rules: ["rules_at"], headphones: ["headphone"], lrcheck: ["lr_check_errors"], volume: ["volume_setting", "volume_system", "volume_listen_s"], quiz: ["quiz_attempts", "quiz_wrong"] };
  const enter = () => { for (const k of RESET[steps[S.idx].type] || []) delete S.session[k]; };
  const canBack = () => { const st = steps[S.idx], prev = steps[S.idx - 1]; return !!(st && prev && BACK_FROM.has(st.type) && BACK_TO.has(prev.type)); };
  const bk = () => (canBack() ? `<button class="ghost back" id="bk">${t("back")}</button>` : "");
  const back = () => { if (!canBack()) return; stop(); S.idx--; S.session.back_count = (S.session.back_count || 0) + 1; enter(); save(); run(); };
  const bindBack = (before) => { const b = $("#bk"); if (b) b.onclick = () => { if (before && before() === false) return; b.disabled = true; back(); }; };
  const next = () => { stop(); S.idx++; enter(); save(); run(); };
  const screens = {
    consent() {
      // The code is assigned at random (from the session id) and nobody can change it: not in the field, not with ?pid=.
      // So no names or other personal data end up in the data (ethics application: "無作為に割り当てた参加者コード").
      const pid = (MODE === "online" ? "W" : "L") + S.session.session_id.slice(0, 6).toUpperCase();   // W = online, L = lab
      show(`<h1>${t("introH")}</h1>${t("intro")}${t("consent", ethicsVals())}
        <label class="check"><input type="checkbox" id="age"><span>${t("consentAge")}</span></label>
        <label class="check"><input type="checkbox" id="ok"><span>${t("consentCheck")}</span></label>
        <p><label>${t("pid")}<br><input type="text" id="pid" value="${pid}" readonly tabindex="-1"></label></p>
        <div class="row"><button id="go" disabled>${t("next")}</button></div><p class="credits">${t("credits")}</p>`);
      const upd = () => { $("#go").disabled = !($("#age").checked && $("#ok").checked); };
      $("#age").onchange = upd; $("#ok").onchange = upd;
      $("#go").onclick = () => { if (!$("#age").checked || !$("#ok").checked) return upd(); S.session.pid = pid; S.session.consent_at = now(); S.session.age18 = true; next(); };
    },
    rules() {   // what every participant has to keep to, same text online and in the lab; ticked before going on
      show(`<h1>${t("rulesH")}</h1>${t("rules")}<label class="check"><input type="checkbox" id="rok"><span>${t("rulesCheck")}</span></label>
        <div class="row"><button id="go" disabled>${t("next")}</button></div>`);
      $("#rok").onchange = () => { $("#go").disabled = !$("#rok").checked; };
      $("#go").onclick = () => { if (!$("#rok").checked) return; S.session.rules_at = now(); next(); };
    },
    headphones() {
      show(`<h1>${t("hpH")}</h1>${t("hp")}<p><label>${t("hpModel")}<br><input type="text" id="hp" maxlength="80"></label></p>
        <label class="check"><input type="checkbox" id="ok"><span>${t("hpCheck")}</span></label>
        <div class="row">${bk()}<button id="go" disabled>${t("next")}</button></div>`);
      bindBack();
      const upd = () => { $("#go").disabled = !($("#ok").checked && $("#hp").value.trim()); };
      $("#ok").onchange = upd; $("#hp").oninput = upd;
      $("#go").onclick = () => { S.session.headphone = $("#hp").value.trim(); next(); };
    },
    lrcheck() {
      let seq, i;
      const begin = (msg) => {
        seq = Math.random() < 0.5 ? ["L", "R"] : ["R", "L"]; i = 0;
        show(`<h1>${t("lrH")}</h1><p>${t("lr")}</p>${msg ? `<p class="warn">${msg}</p>` : ""}
          <div class="lr"><button id="pl" class="playbig" aria-label="${t("play")}"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></button>
          <div class="row"><button class="ghost" id="bl" disabled>${t("left")}</button><button class="ghost" id="br" disabled>${t("right")}</button></div><p class="note" id="st">0 / 2</p></div>
          ${canBack() ? `<div class="row">${bk()}</div>` : ""}`);
        bindBack(stopTone);
        $("#pl").onclick = () => {   // one beep at a time: repeated clicks would stack the tones (8 clicks = about 13 dB above the loudest stimulus)
          const pl = $("#pl"); pl.disabled = true; beep(seq[i]); $("#bl").disabled = $("#br").disabled = false;
          setTimeout(() => { if (pl.isConnected) pl.disabled = false; }, 1400);
        };
        const ans = (a) => {
          if (a !== seq[i]) { S.session.lr_check_errors = (S.session.lr_check_errors || 0) + 1; save(); return begin(t("lrWrong")); }
          i++; $("#bl").disabled = $("#br").disabled = true; $("#st").textContent = `${i} / 2`;
          if (i === 2) show(`<h1>${t("lrH")}</h1><p>${t("lrOk")}</p><div class="row">${bk()}<button id="go">${t("next")}</button></div>`), ($("#go").onclick = next), bindBack(stopTone);
        };
        $("#bl").onclick = () => ans("L"); $("#br").onclick = () => ans("R");
      };
      let tone = null;
      function stopTone() { if (tone) { try { tone.stop(); } catch (e) { /* already stopped */ } tone = null; } }
      const beep = (side) => { // three short tones in one ear; a tone still playing (e.g. after a wrong answer restarted the check) is stopped first
        stopTone();
        const c = ac(), m = c.createChannelMerger(2), g = c.createGain(), o = c.createOscillator(); tone = o;
        o.frequency.value = 500; g.gain.value = 0; o.connect(g); g.connect(m, 0, side === "L" ? 0 : 1); m.connect(c.destination);
        const t0 = c.currentTime + 0.05;
        for (let k = 0; k < 3; k++) { g.gain.setValueAtTime(0, t0 + k * 0.4); g.gain.linearRampToValueAtTime(0.1, t0 + k * 0.4 + 0.02); g.gain.setValueAtTime(0.1, t0 + k * 0.4 + 0.22); g.gain.linearRampToValueAtTime(0, t0 + k * 0.4 + 0.25); }
        o.start(t0); o.stop(t0 + 1.3);
      };
      begin("");
    },
    async volume() {
      await preload([["practice", design.volume]]);
      const buf = await load("practice", design.volume);
      const LAB = MODE === "lab";   // lab: the experimenter types the device setting (required); online: optional self-report
      show(`<h1>${t("volH")}</h1>${t("vol")}${LAB ? `<p>${t("volLab")}</p>` : ""}<div class="row"><button id="pl">${t("play")}</button></div>
        <p><label>${t(LAB ? "volSetLab" : "volSetOnline")}<br><input type="text" id="vs" maxlength="40" value="${(S.session.volume_setting || "").replace(/"/g, "")}"></label></p>
        <div class="row">${bk()}<button id="go" disabled>${t("volDone")}</button></div>`);
      let t0 = 0, heard = 0, listened = false, typed = false, sys = null, leaving = false;
      const upd = () => { const b = $("#go"); if (b && !leaving) b.disabled = !(listened && (!LAB || $("#vs").value.trim())); };
      $("#vs").oninput = () => { typed = true; upd(); };
      // lab on the Mac started by start_lab.command: the local server reports the macOS output volume (0-100); the field follows it until someone types
      const poll = LAB ? setInterval(async () => {
        if (!$("#vs")) { clearInterval(poll); return; }
        sys = await sysvol(); if (sys !== null && !typed && $("#vs")) { $("#vs").value = "mac " + sys; upd(); }
      }, 700) : 0;
      $("#pl").onclick = () => {
        if (cur) { stop(); return; }
        t0 = performance.now(); $("#pl").textContent = t("stop");
        play(buf, { loop: true, onstop: () => { heard += (performance.now() - t0) / 1000; const b = $("#pl"); if (b) b.textContent = t("play"); } });
        setTimeout(() => { listened = true; upd(); }, DEBUG ? 300 : 3000);
      };
      bindBack(() => { if (leaving) return false; leaving = true; clearInterval(poll); stop(); });
      $("#go").onclick = async () => { if (leaving) return; leaving = true; if ($("#bk")) $("#bk").disabled = true; /* "Next" waits for the Mac volume reading: no "Back" meanwhile */ $("#go").disabled = true; clearInterval(poll); S.session.volume_setting = $("#vs").value.trim(); if (LAB) S.session.volume_system = await sysvol(); stop(); S.session.volume_listen_s = Math.round(heard * 10) / 10; next(); };
    },
    instructions() { show(`<h1>${t("insH")}</h1>${t("ins")}<div class="row">${bk()}<button id="go">${t("next")}</button></div>`); $("#go").onclick = next; bindBack(); },
    quiz() {
      // comprehension check on the meaning of the questions (no sound). Wrong answers show the explanation; retry until all correct.
      const items = [["qz1", "a"], ["qz2", "b"], ["qz3", "a"]], opts = { qz1: ["c", "a", "d", "b"], qz2: ["d", "a", "b", "c"], qz3: ["b", "a"] };
      const ch = { a: "qzHL", b: "qzLH", c: "qzHH", d: "qzLL" }; // labels for q1/q3 combinations: a = Q1 low, Q3 high ...
      // the three rating questions as on the rating screen (question + both end labels), for reference while answering (not answerable here)
      const ref = `<div class="qref"><p class="note">${t("qzRef")}</p>` + ["q1", "q2", "q3"].map((q) => `<div class="q">${qtext(t(q))}${scale("ref_" + q, t(q + "a"), t(q + "b"))}</div>`).join("") + `</div>`;
      show(`<h1>${t("qzH")}</h1><p>${t("qz")}</p>` + ref + items.map(([k]) => `<div class="q quiz" id="${k}"><div class="t">${t(k)}</div>` +
        opts[k].map((o) => `<label class="check"><input type="radio" name="${k}" value="${o}"><span>${t(k === "qz3" ? "qz3" + o : ch[o])}</span></label>`).join("") +
        `<p class="why" hidden>${t(k + "why")}</p></div>`).join("") + `<div class="row">${bk()}<button id="go" disabled>${t("qzCheck")}</button></div>`);
      bindBack();
      app.querySelectorAll(".qref input").forEach((e) => { e.disabled = true; e.tabIndex = -1; });
      const upd = () => { $("#go").disabled = !items.every(([k]) => val(k)); };
      app.querySelectorAll(".quiz input").forEach((e) => (e.onchange = upd));
      S.session.quiz_wrong = S.session.quiz_wrong || {};
      $("#go").onclick = () => {
        S.session.quiz_attempts = (S.session.quiz_attempts || 0) + 1;
        let allOk = true;
        items.forEach(([k, right]) => {
          const okk = val(k) === right, box = $("#" + k);
          box.classList.toggle("bad", !okk); box.classList.toggle("good", okk); box.querySelector(".why").hidden = okk;
          if (!okk) { allOk = false; S.session.quiz_wrong[k] = (S.session.quiz_wrong[k] || 0) + 1; }
        });
        save();
        if (allOk) return next();
        $("#go").textContent = t("qzRetry"); window.scrollTo(0, 0);
      };
    },
    async practiceIntro() {
      await preload(design.practice.map((p) => ["practice", p.file]));
      prefetchNext();
      show(`<h1>${t("pracH")}</h1><p>${t("prac")}</p><div class="row">${bk()}<button id="go">${t("start")}</button></div>`); $("#go").onclick = next; bindBack();
    },
    practiceEnd() { show(`<h1>${t("pracH")}</h1><p>${t("pracEnd")}</p><div class="row"><button id="go">${t("next")}</button></div>`); $("#go").onclick = next; },
    async seat(st) {
      buffers.clear();   // decoded sounds of the earlier seat
      const files = seatFiles(S.idx);
      for (const k of [...raw.keys()]) if (!files.some(([a, b]) => a + "/" + b === k)) raw.delete(k);
      await preload(files); await preloadPic(st.seat);
      prefetchNext();
      const ref = await load("main", design.references[st.seat]);
      showIn(st.seat, `<div class="panel">
        <h1>${t("seatH", { seat: seatName(st.seat) })}</h1><p>${t("seatView")}</p>
        <p>${t("seatRef")}</p><p>${t("seatCount", { count: st.count })}</p>
        <div class="row"><button id="pl">${t("refPlay")}</button><button id="go" disabled>${t("next")}</button></div></div>`);
      $("#pl").onclick = () => {
        $("#pl").disabled = true; $("#pl").textContent = t("refPlaying");
        play(ref, { onstop: () => { const b = $("#go"); if (b) b.disabled = false; S.session["ref_played_" + st.seat] = (S.session["ref_played_" + st.seat] || 0) + 1; save(); } });
      };
      $("#go").onclick = next;
    },
    async trial(st) {
      const kind = st.practice ? "practice" : "main";
      if (st.practice || S.idx > 0) prefetchNext();   // also after a resume in the middle of the practice or of a block
      let buf;
      try { buf = await load(kind, st.file); } catch (e) { await preload([[kind, st.file]]); buf = await load(kind, st.file); }
      const tag = st.practice ? t("practiceTag", { n: st.n, of: st.of, seat: seatName(st.seat) }) : t("progress", { seat: seatName(st.seat), n: st.n, of: st.of });
      showIn(st.seat, `<div class="panel trialpanel">
        <div class="head"><span class="tag">${tag}</span><button id="pl">${t("play")}</button><div class="bar"><i id="pb"></i></div><button id="go" disabled>${t("next")}</button></div>
        <p class="note">${t("trialHint", { s: CFG.minListenS })}</p>
        <div id="qs" class="locked">
          <div class="q">${qtext(t("q1"))}<div class="withdk">${scale("q1", t("q1a"), t("q1b"))}<label class="dk"><input type="checkbox" id="q1dk"><span>${t("q1dk")}</span></label></div></div>
          <div class="q">${qtext(t("q2"))}<div class="withdk">${scale("q2", t("q2a"), t("q2b"))}<label class="reason" hidden><span>${t("q2why")}</span><input type="text" id="q2r" maxlength="500" autocomplete="off"></label></div></div>
          <div class="q">${qtext(t("q3"))}${scale("q3", t("q3a"), t("q3b"))}</div>
        </div></div>`);
      const inputs = app.querySelectorAll("#qs input"); inputs.forEach((e) => (e.disabled = true));
      const goLabel = t("next");
      let plays = 0, heard = 0, t0 = null, tFirst = null, unlocked = false, timer = null;
      const listened = () => heard + (t0 != null ? Math.min((performance.now() - t0) / 1000, buf.duration) : 0);
      const tick = () => {
        const pb = $("#pb"); if (!pb) return clearInterval(timer);
        pb.style.width = (t0 != null ? Math.min(100, 100 * (performance.now() - t0) / 1000 / buf.duration) : 0) + "%";
        // answers can be chosen as soon as the sound starts; "next" opens after MIN seconds of listening (count-down on the button)
        const left = MIN - listened();
        if (!unlocked && left <= 0) { unlocked = true; gate(); }
        const g = $("#go"); if (g) g.textContent = unlocked || tFirst == null ? goLabel : `${goLabel} · ${Math.ceil(left)}`;
      };
      // Q2 = 1 or 2: a reason must be written (also for practice and hidden references); 3 or more: the box goes away and is emptied
      const needReason = () => val("q2") != null && val("q2") <= 2;
      const complete = () => !!(val("q1") && val("q2") && val("q3")) && (!needReason() || $("#q2r").value.trim() !== "");
      const gate = () => {
        const box = $(".reason"); if (box) { const need = needReason(); if (box.hidden === need) { box.hidden = !need; if (!need) $("#q2r").value = ""; } }
        const g = $("#go"); if (g) g.disabled = !(unlocked && complete());
      };
      timer = setInterval(tick, 50);
      const start = () => {
        plays++; t0 = performance.now(); if (tFirst == null) { tFirst = t0; $("#qs").classList.remove("locked"); inputs.forEach((e) => (e.disabled = false)); }
        $("#pl").textContent = t("stop");
        play(buf, { onstop: () => { heard = listened(); t0 = null; const b = $("#pl"); if (b) b.textContent = t("replay"); } });
      };
      $("#pl").onclick = () => { if (cur) { stop(); return; } start(); };
      bindScales(app, gate); $("#q2r").addEventListener("input", gate);
      // the sound starts by itself (one click less per sound) when the browser allows it; otherwise the play button is used
      if (CFG.autoPlay && ac().state === "running") setTimeout(() => { if ($("#pl") && tFirst == null && !cur) start(); }, 350);
      $("#go").onclick = () => {
        if (steps[S.idx] !== st || !unlocked || !complete()) return;   // only once, and only a complete answer
        const rec = { q1: val("q1"), q1_hard: $("#q1dk").checked ? 1 : 0, q2: val("q2"), q3: val("q3"), q2_reason: needReason() ? $("#q2r").value.trim() : "" };
        stop(); clearInterval(timer);
        if (!st.practice) {
          S.trials.push({ session_id: S.session.session_id, index: st.index, block: st.block, seat: st.seat, rep: st.rep, n: st.n, file: st.file, hidden: st.hidden, itdg_ms: st.itdg, level_ratio_db: st.lr,
            q1: rec.q1, q1_hard: rec.q1_hard, q2: rec.q2, q3: rec.q3, plays, listen_s: Math.round(heard * 100) / 100, rt_s: Math.round((performance.now() - tFirst) / 10) / 100, at: now(), q2_reason: rec.q2_reason });
          const last = steps[S.idx + 1].type !== "trial";
          S.idx++; save();
          if (last) send(false); // end of a seat: send what we have, do not wait
          return run();
        }
        next();
      };
    },
    break_(st) {
      const seats = steps.filter((x) => x.type === "seat");
      show(`<div class="mid"><p class="eyebrow">${t("breakH")}</p><h1>${t("brkDone", { seat: seatName(seats[st.block - 1].seat) })}</h1>
        <ul class="seats">` + seats.map((x) => `<li class="${x.block <= st.block ? "done" : x.block === st.block + 1 ? "now" : ""}"><b>${seatName(x.seat)}</b><span>${
          x.block <= st.block ? `${x.count} / ${x.count}` : t(x.block === st.block + 1 ? "brkNextN" : "brkN", { count: x.count })}</span></li>`).join("") + `</ul>
        <p>${t("brk")}</p><div class="row"><button id="go">${t("brkNext")}</button></div></div>`);
      $("#go").onclick = next;
    },
    post() {
      show(`<h1>${t("postH")}</h1>
        <div class="q"><div class="t">${t("p1")}</div>${scale("p1", t("pLo"), t("pHi"))}</div>
        <div class="q"><div class="t">${t("p2")}</div>${["a", "b", "c", "d"].map((k) => `<label class="check"><input type="checkbox" name="p2" value="${k}"><span>${t("p2" + k)}</span></label>`).join("")}<input type="text" id="p2o" maxlength="200"></div>
        <div class="q"><div class="t">${t("p3")}</div>${scale("p3", t("pLo"), t("pHi"))}</div>
        <div class="q"><div class="t">${t("p4")}</div><input type="number" id="p4" min="0" max="80" step="1" style="max-width:120px"></div>
        <div class="q"><div class="t">${t("p5")}</div>${["yes", "no", "dk"].map((k) => `<label class="check"><input type="radio" name="p5" value="${k}"><span>${t(k)}</span></label>`).join("")}</div>
        <div class="q"><div class="t">${t("p7")}</div>${["yes", "no"].map((k) => `<label class="check"><input type="radio" name="p7" value="${k}"><span>${t(k)}</span></label>`).join("")}</div>
        <div class="q"><div class="t">${t("p6")}</div><textarea id="p6" maxlength="2000"></textarea></div>
        <div class="row"><button id="go" disabled>${t("submit")}</button></div>`);
      const upd = () => { $("#go").disabled = !(val("p1") && val("p3") && val("p5") && val("p7")); };
      bindScales(app, upd); app.querySelectorAll('input[name="p5"], input[name="p7"]').forEach((e) => (e.onchange = upd));
      $("#go").onclick = () => {
        S.session.post = { q1q3_difficult: val("p1"), unstable_how: [...app.querySelectorAll('input[name="p2"]:checked')].map((e) => e.value).join(""), unstable_other: $("#p2o").value.trim(),
          fatigue: val("p3"), experience_years: ((v) => (v === "" || !(Number(v) >= 0 && Number(v) <= 80) ? null : Number(v)))($("#p4").value), hearing_problem: val("p5"), prior_participation: val("p7"), comments: $("#p6").value.trim() };
        S.session.finished_at = now(); next();
      };
    },
    async end() {
      window.onbeforeunload = null;
      show(`<h1>${t("endH")}</h1><p>${t("sending")}</p>`);
      if (MODE === "lab" && S.session.volume_system_end === undefined) S.session.volume_system_end = await sysvol();   // differs from volume_system if the volume was changed during the session
      const ok = await send(true);
      S.done = true; save();
      const code = String(S.session.pid || "").replace(/[<>&"]/g, "");
      const page = (ok) => {
        show(`<h1>${t("endH")}</h1><p class="${ok ? "" : "warn"}">${t(ok ? "endOk" : "endFail")}</p><p class="code">${t("endCode", { pid: code })}</p>
          <div class="row">${ok ? "" : `<button id="rs">${t("resend")}</button>`}<button class="ghost" id="dl">${t("download")}</button></div>`);
        $("#dl").onclick = download;
        if (!ok) $("#rs").onclick = async () => { $("#rs").disabled = true; page(await send(true)); };   // e.g. the Wi-Fi came back
      };
      page(ok);
    }
  };
  function run() {
    const st = steps[S.idx];
    // the screen being left stays visible while the next one loads its sound: switch its controls off, or a second click on it would count again
    app.querySelectorAll("button, input, textarea").forEach((e) => { e.disabled = true; });
    if (DEBUG) console.log("step", S.idx, st);
    (screens[st.type === "break" ? "break_" : st.type])(st);
  }

  // ---------- start ----------
  async function setLang(lang) { const r = await fetch(`i18n/${lang}.json`); if (!r.ok) throw new Error(r.status + " i18n/" + lang); T = await r.json(); document.documentElement.lang = lang; document.title = t("title"); }
  const build = () => window.P2Design.buildSteps(design, S.session.seat_order, S.session.seed, { mode: MODE, repetitions: CFG.repetitions, trialsPerRep: DEBUG ? 2 : 0 });
  async function assignOrder() {
    const o = Q.get("order"); if (o && CFG.seatOrders.includes(o)) return [o, "url"];
    if (M.assign && !DEBUG) {   // the Apps Script answers in about 2-3 s; without an answer within 8 s a random order is used
      const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 8000);
      try { const x = await (await fetch(M.assign, { cache: "no-store", signal: ctl.signal })).json(); if (CFG.seatOrders.includes(x.order)) return [x.order, "server"]; } catch (e) { /* timeout or error: fall through */ } finally { clearTimeout(timer); }
    }
    return [CFG.seatOrders[Math.floor(Math.random() * CFG.seatOrders.length)], "random"];
  }
  let started = false;   // fresh() runs once per page: a second click while the order is being fetched would make a second session and a second assign row
  async function fresh(lang) {
    if (started) return; started = true;
    await setLang(lang);
    const rnd = new Uint32Array(3); crypto.getRandomValues(rnd);
    const [order, src] = await assignOrder();
    S = { idx: 0, sent: 0, done: false, trials: [], session: { session_id: rnd[1].toString(16).padStart(8, "0") + rnd[2].toString(16).padStart(8, "0"), pid: "", mode: MODE, lang, version: CFG.version, debug: DEBUG,
      seat_order: order, seat_order_source: src, seed: rnd[0], min_listen_s: MIN, auto_play: !!CFG.autoPlay, stimulus_set: design.stimulus_set.brir_sofa_sha256.slice(0, 12), audio_ext: M.ext,
      user_agent: navigator.userAgent, screen: `${screen.width}x${screen.height}`, started_at: now() } };
    steps = build(); S.nsteps = steps.length; save(); go();
  }
  function go() { window.onbeforeunload = (e) => { e.preventDefault(); e.returnValue = ""; }; run(); }
  window.__p2 = { state: () => S, steps: () => steps };

  function bootFail(e) {   // design or language file could not be loaded: say so (three languages, the texts may be what is missing)
    console.error(e); document.body.classList.remove("immersive"); if (bg) bg.hidden = true;
    app.innerHTML = `<div class="card"><p class="warn">ページを読み込めませんでした。再読み込みしてください。<br>페이지를 불러오지 못했습니다. 새로고침해 주세요.<br>The page could not be loaded. Please reload.</p><div class="row"><button id="rl">↻</button></div></div>`;
    $("#rl").onclick = () => location.reload();
  }
  const stepsOf = (ses) => window.P2Design.buildSteps(design, ses.seat_order, ses.seed, { mode: MODE, repetitions: CFG.repetitions, trialsPerRep: DEBUG ? 2 : 0 });
  function readSaved() {   // an unfinished session of this mode and version that can really be continued, or null
    let x = null; try { x = JSON.parse(store.get()); } catch (e) { return null; }
    const s = x && x.session;
    if (!x || typeof x !== "object" || x.done || !s || typeof s !== "object" || s.debug !== DEBUG || s.version !== CFG.version) return null;
    if (!LANGS.includes(s.lang) || !CFG.seatOrders.includes(s.seat_order) || typeof s.seed !== "number" || typeof s.session_id !== "string") return null;
    if (!Array.isArray(x.trials) || !Number.isInteger(x.idx) || x.idx < 0 || !Number.isInteger(x.sent) || x.sent < 0 || x.sent > x.trials.length) return null;
    const n = stepsOf(s).length;
    if (x.idx >= n || (x.nsteps && x.nsteps !== n)) return null;   // saved by a build with a different sequence of screens
    return x;
  }
  try {
    design = await (await fetch("design.json")).json();
    const saved = readSaved();
    if (saved) {
      await setLang(saved.session.lang);
      const total = stepsOf(saved.session).filter((x) => x.type === "trial" && !x.practice).length;
      // code and progress are shown so that a session left by the previous participant is not continued by mistake
      show(`<div class="mid"><p>${t("resumeQ")}</p><p class="code">${cleanPid(saved.session.pid) || "—"} · ${saved.trials.length} / ${total}</p><div class="row"><button id="y">${t("resumeYes")}</button><button class="ghost" id="n">${t("resumeNo")}</button></div></div>`);
      $("#y").onclick = () => { S = readSaved() || saved; steps = build(); save(); go(); };   // read again: another tab may have gone on since this prompt appeared
      $("#n").onclick = () => { store.del(); location.reload(); };
      return;
    }
    const ql = Q.get("lang");
    const LOADING = "불러오는 중 / 読み込み中 / Loading…";
    if (LANGS.includes(ql)) { show(`<div class="mid"><p class="note">${LOADING}</p></div>`); return await fresh(ql); }
    show(`<div class="mid"><p class="eyebrow">언어 / 言語 / Language</p><div class="langs"><button class="ghost" data-l="ko">한국어</button><button class="ghost" data-l="ja">日本語</button><button class="ghost" data-l="en">English</button></div><p class="note" id="ld" hidden>${LOADING}</p></div>`);
    app.querySelectorAll("[data-l]").forEach((b) => (b.onclick = () => {
      app.querySelectorAll("[data-l]").forEach((x) => { x.disabled = true; }); $("#ld").hidden = false;   // visible at once: the order request takes a few seconds
      fresh(b.dataset.l).catch(bootFail);
    }));
  } catch (e) { bootFail(e); }
})();
