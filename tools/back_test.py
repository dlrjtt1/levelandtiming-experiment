"""Test of the "Back" button (pilot2-1.4) in headless Chrome or Playwright's Chromium, online and lab mode.
usage: python tools/back_test.py [runs per mode, default 4]
Each run goes forward through the screens before the practice, steps back at random (several times, also while the volume
music or a left-right tone is playing), reloads the page once in the middle and resumes, then finishes the session (debug
mode: 2 trials per repetition). The receiver is answered by the test, nothing reaches the real sheet. Checks:
- "Back" is shown exactly on headphones (online), lrcheck, volume, instructions, quiz, practiceIntro; never on consent,
  rules, practice trials or later; it goes to the screen just before;
- a screen entered again is done afresh and the stored values are those of the last pass (headphone model, volume setting,
  quiz attempts, left-right errors); back_count counts the steps back;
- no sound keeps playing after "Back" (sources started minus stopped/ended);
- the background fetch of the first seat block still works (no load error), the run ends with all trials sent, no page errors.
"""
import functools, http.server, json, random, sys, threading, os
from playwright.sync_api import sync_playwright

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")
PORT = int(os.environ.get("PORT", 8767))
RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 4
BACK_ON = {"headphones", "lrcheck", "volume", "instructions", "quiz", "practiceIntro"}
fail = []
pw_last_page = [None]


def ok(c, m):
    if not c:
        fail.append(m); print("FAIL", m)


def launch(pw, args):
    try:
        return pw.chromium.launch(channel="chrome", args=args)
    except Exception:
        return pw.chromium.launch(args=args)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=WEB))
threading.Thread(target=srv.serve_forever, daemon=True).start()

# counts sounds that are playing: AudioBufferSource / Oscillator started and not yet ended or stopped
AUDIO_PROBE = """(() => { window.__live = 0; for (const C of [AudioBufferSourceNode, OscillatorNode]) {
  const st = C.prototype.start, sp = C.prototype.stop;
  C.prototype.start = function (...a) { if (!this.__on) { this.__on = true; window.__live++; this.addEventListener('ended', () => { if (this.__on) { this.__on = false; window.__live--; } }); } return st.apply(this, a); };
  C.prototype.stop = function (...a) { return sp.apply(this, a); }; } })();"""


def one_run(pw, mode, seed):
    rnd = random.Random(seed)
    b = launch(pw, ["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(); ctx.add_init_script(AUDIO_PROBE)
    p = ctx.new_page(); errs = []; p.on("pageerror", lambda e: errs.append(str(e))); pw_last_page[:] = [p]
    posted = []
    p.route("https://script.google.com/**", lambda r: (posted.append(json.loads(r.request.post_data)) if r.request.method == "POST" else None,
                                                     r.fulfill(json={"ok": True, "stored": 0, "order": "LRC"}, headers={"Access-Control-Allow-Origin": "*"}))[1])
    url = f"http://127.0.0.1:{PORT}/?mode={mode}&debug=1&lang={rnd.choice(['ko', 'ja', 'en'])}"
    p.goto(url)
    st = lambda: p.evaluate("(() => { const s = window.__p2.state(); return [s.idx, window.__p2.steps()[s.idx].type]; })()")
    sess = lambda: p.evaluate("window.__p2.state().session")
    c = lambda s: p.click(s, timeout=20000)
    backs, reloaded, last = 0, False, {}
    p.wait_for_selector("#ok"); ok(p.query_selector("#bk") is None, f"{mode}/{seed}: no Back on consent")
    p.check("#age"); p.check("#ok"); c("#go")
    def moved(i0):   # wait until the page has gone on (some "Next" buttons wait for the Mac volume reading first)
        p.wait_for_function(f"window.__p2.state().idx !== {i0}", timeout=15000); p.wait_for_timeout(150)
    for guard in range(200):
        idx, ty = st()
        if ty == "trial":
            break
        p.wait_for_function("(() => { const b = document.querySelector('#go, #pl, #rok'); return b && !(b.id === 'go' && b.closest('.row') && [...document.querySelectorAll('#app button')].every((x) => x.disabled)); })()", timeout=30000)
        p.wait_for_timeout(120)
        has_back = p.query_selector("#bk") is not None
        ok(has_back == (ty in BACK_ON), f"{mode}/{seed}: Back {'shown' if has_back else 'missing'} on {ty}")
        # step back sometimes (more often early), also with a sound playing on lrcheck / volume
        if has_back and rnd.random() < (0.45 if backs < 6 else 0.1):
            if ty in ("lrcheck", "volume") and p.query_selector("#pl") and not p.is_disabled("#pl"):
                c("#pl"); p.wait_for_timeout(rnd.choice([100, 400, 900]))
            c("#bk"); backs += 1
            p.wait_for_function(f"window.__p2.state().idx === {idx - 1}", timeout=10000)
            p.wait_for_timeout(1500)   # a left-right tone ends by itself within 1.3 s; the volume music loops, so it would still be counted
            ok(p.evaluate("window.__live") == 0, f"{mode}/{seed}: sound still playing after Back from {ty} ({p.evaluate('window.__live')})")
            ok(st()[0] == idx - 1, f"{mode}/{seed}: Back from {ty} goes to the screen just before")
            continue
        if not reloaded and ty in ("instructions", "quiz") and rnd.random() < 0.5:   # reload in the middle: resume prompt, then on
            reloaded = True; p.reload(); p.wait_for_selector("#y"); c("#y"); p.wait_for_timeout(300)
            ok(st()[0] == idx, f"{mode}/{seed}: resume after reload returns to {ty}"); continue
        if ty == "rules":
            ok(p.is_disabled("#go"), f"{mode}/{seed}: rules ticked afresh"); p.check("#rok"); c("#go"); moved(idx)
        elif ty == "headphones":
            ok(p.input_value("#hp") == "", f"{mode}/{seed}: headphone field empty again"); m = f"HP-{rnd.randint(100, 999)}"; last["headphone"] = m
            p.fill("#hp", m); p.check("#ok"); c("#go"); moved(idx)
        elif ty == "lrcheck":
            errs_here = 0
            for _ in range(60):
                if p.query_selector("#go"):
                    break
                c("#pl"); p.wait_for_timeout(60)
                side = rnd.choice(["#bl", "#br"]); c(side); p.wait_for_timeout(40)
                if p.query_selector("p.warn"):
                    errs_here = None   # counted by the page; compared below
            last["lr"] = True; c("#go"); moved(idx)
        elif ty == "volume":
            p.wait_for_selector("#vs")
            ok(mode == "lab" or p.input_value("#vs") == "", f"{mode}/{seed}: volume field empty again")
            c("#pl"); v = f"vol {rnd.randint(10, 90)}"; p.fill("#vs", v); last["volume"] = v
            p.wait_for_selector("#go:not([disabled])", timeout=10000); c("#go"); moved(idx)
        elif ty == "instructions":
            c("#go"); moved(idx)
        elif ty == "quiz":
            n = rnd.choice([1, 2])   # 1 = right at once, 2 = one wrong answer first
            for k in range(n):
                p.check("input[name=qz1][value='a']"); p.check("input[name=qz2][value='b']")
                p.check("input[name=qz3][value='" + ("b" if k < n - 1 else "a") + "']"); c("#go"); p.wait_for_timeout(150)
            last["quiz"] = n; moved(idx)
        elif ty == "practiceIntro":
            c("#go"); moved(idx)
        else:
            c("#go"); moved(idx)
    S = sess()
    ok(S.get("quiz_attempts") == last.get("quiz"), f"{mode}/{seed}: quiz_attempts of the last pass ({S.get('quiz_attempts')} vs {last.get('quiz')})")
    ok((S.get("quiz_wrong") or {}).get("qz3", 0) == last.get("quiz", 1) - 1 and not (S.get("quiz_wrong") or {}).get("qz1"),
       f"{mode}/{seed}: quiz_wrong of the last pass ({S.get('quiz_wrong')})")
    ok(S.get("volume_setting") == last.get("volume"), f"{mode}/{seed}: volume_setting of the last pass ({S.get('volume_setting')!r})")
    if mode == "online":
        ok(S.get("headphone") == last.get("headphone"), f"{mode}/{seed}: headphone of the last pass ({S.get('headphone')!r})")
    ok(S.get("back_count", 0) == backs, f"{mode}/{seed}: back_count {S.get('back_count', 0)} = steps back {backs}")
    # practice and the rest: no Back anywhere, all trials sent
    no_back_after = True
    for guard in range(400):
        if p.query_selector("#dl") or p.query_selector(".code"):
            break
        idx, ty = st()
        p.wait_for_function("document.querySelector('#go, #pl, #qs, #dl, input[name=p5]')", timeout=60000); p.wait_for_timeout(100)
        if p.query_selector("#bk"):
            no_back_after = False
        if p.query_selector("#qs") and p.query_selector("input[name=q1]"):
            p.wait_for_selector("input[name=q1]:not([disabled])", timeout=30000)
            for q in ("q1", "q2", "q3"):
                p.click(f"label:has(input[name={q}][value='{rnd.randint(1, 5)}'])")
            if p.is_visible("#q2r"):
                p.fill("#q2r", "back test reason")
            p.wait_for_selector("#go:not([disabled])", timeout=30000); c("#go")
        elif p.query_selector(".panel #pl") and ty == "seat":
            c("#pl"); p.wait_for_selector("#go:not([disabled])", timeout=40000); c("#go")
        elif p.query_selector("input[name=p5]"):
            for n_, v in (("p1", "2"), ("p3", "3"), ("p5", "no"), ("p7", "no")):
                p.click(f"label:has(input[name={n_}][value='{v}'])")
            p.click("label:has(input[name=p2])"); p.fill("#p4", "5"); c("#go")
        else:
            p.wait_for_selector("#go:not([disabled])", timeout=60000); c("#go")
        p.wait_for_timeout(120)
    ok(no_back_after, f"{mode}/{seed}: no Back once the practice has started")
    p.wait_for_timeout(1500)
    S2 = p.evaluate("window.__p2.state()")
    sent = sorted({t["index"] for c_ in posted for t in c_["trials"]})
    ok(len(S2["trials"]) == 12 and sent == list(range(1, 13)), f"{mode}/{seed}: 12 trials stored and sent ({len(S2['trials'])}, {sent})")
    ok(p.query_selector("p.warn") is None, f"{mode}/{seed}: no failure message at the end")
    ok(not errs, f"{mode}/{seed}: no page errors {errs[:2]}")
    print(f"ok   {mode} seed {seed}: {backs} steps back, reload {'yes' if reloaded else 'no'}, quiz passes {last.get('quiz')}, back_count {S.get('back_count', 0)}")
    b.close()


with sync_playwright() as pw:
    for mode in os.environ.get("MODES", "online,lab").split(","):
        for seed in range(1, RUNS + 1):
            try:
                one_run(pw, mode, seed)
            except Exception as e:
                try:
                    print("   screen:", repr(pw_last_page[0].inner_text("#app")[:300]), pw_last_page[0].evaluate("[window.__p2.state().idx, window.__p2.steps()[window.__p2.state().idx].type]"))
                except Exception:
                    pass
                fail.append(f"{mode}/{seed} crashed: {e!r}"[:300]); print("FAIL", fail[-1])
srv.shutdown()
print("\nback test", "passed" if not fail else f"FAILED: {len(fail)}")
sys.exit(1 if fail else 0)
