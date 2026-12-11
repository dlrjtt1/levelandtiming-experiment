"""Pilot-2 analysis: cleaning -> screening -> planned contrasts -> mixed model -> data quality -> figures and a report.

usage:
  python analysis/run_analysis.py --sheet trials.csv sessions.csv [--out out/] [--version pilot2-1.4]
  python analysis/run_analysis.py --json results/*.json [--out out/]

Everything that decides the result was fixed before data collection (project docs 2026-11-25_pilot2_short_version,
2026-11-27_pilot2_dryrun_power, research proposal H1-H3):
- exclusion criteria A and B (same code as tools/screening.py) and C (eligibility: answered "yes" to the post-question on hearing
  problems; "don't know" is kept, decided 2026-11-28 before any data) and D (repeat participation: answered "yes" to the
  post-question on taking part before, decided 2026-11-29 before any data) and E (online device: online sessions whose
  recorded screen ("WxH", CSS px) has a shorter side < 600 px, i.e. a phone, held upright or sideways; lab sessions are not
  checked; an empty or unreadable screen value is not excluded and only counted; decided 2026-12-01 before any data);
  the analysis is reported with and without them
- primary inference = one-sample t-tests over listeners on each listener's contrast of mean answers (the test the power
  analysis assumed), effect = mean difference in answer points with 95 % CI and d_z
- families: H1 over Q1-Q3 (Holm); four neighbouring level steps (Bonferroni .05/4); -9 vs -6 equivalence by TOST, +-0.3 points;
  ITDG pairs over 0/20/40 ms (Holm); H2 ITDG x seat as in the power analysis; ITDG x level is exploratory
- linear mixed model (random intercept per listener) with likelihood-ratio tests per term, sum coding: supporting, not primary
- cumulative link mixed model with the same terms (clmm.py): sensitivity analysis for treating the 1-5 answers as numbers
- conditions in which Q1-Q3 all stay above the midpoint (lower 95 % CI bound > 3): exploratory description
- Q1-Q3 merge rule (fixed 2026-11-30): median over listeners of r13 (Spearman Q1-Q3, 60 trials) >=
  r_ref = geometric mean of the group medians of the seat-C retest Spearman correlations of Q1 and Q3 (no listener dropped;
  a group median <= 0 -> separate) -> the main tests are repeated on q13 = (q1 + q3) / 2;
  exploratory: per-listener (Q1 contrast - Q3 contrast) for the ITDG pairs and H2, mean and 95 % CI
Lab (in-person) and online data are analysed separately; lab is the main data set.
"""
import argparse, os, re, sys
import numpy as np, pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(__file__))
import load  # noqa: E402

ITEMS = {"q1": "Q1 direction", "q2": "Q2 naturalness", "q3": "Q3 stability"}
LEVELS, ITDGS, SEATS = [-9, -6, -3, 0, 6], [0, 20, 40], ["L", "C", "R"]
N_TRIALS = 64
A_Q2_MAX, A_MIN_FAILS, B_LIMIT = 2, 2, 1.6
TOST_BOUND = 0.3


# ---------------------------------------------------------------- cleaning and screening
def clean(t, s, version, since=""):
    log = []
    s = s.copy()
    s["n_trials"] = s["session_id"].map(t.groupby("session_id").size()).fillna(0).astype(int)
    s["finished"] = s["finished_at"].notna() if "finished_at" in s else False
    drop = pd.Series("", index=s.index)
    drop[s["debug"]] = "debug run"
    drop[(drop == "") & s["pid"].fillna("").str.upper().str.contains("TEST")] = "test participant code"
    if since:   # sessions before the first day of data collection (function checks of the site and procedure) are not data
        t0 = (s["consent_at"].fillna(s["started_at"]) if "consent_at" in s else s["started_at"])
        cut = pd.Timestamp(since, tz="Asia/Tokyo")
        drop[(drop == "") & (t0 < cut)] = f"before {since} (function check, not data)"
    if version:
        drop[(drop == "") & (s["version"] != version)] = "other site version"
    drop[(drop == "") & ((s["n_trials"] < N_TRIALS) | ~s["finished"])] = "incomplete"
    s["drop_reason"] = drop
    keep = s[drop == ""].sort_values("started_at")
    dup = keep.duplicated("pid", keep="first")          # same participant code twice: keep the first complete session
    s.loc[keep.index[dup], "drop_reason"] = "repeat session of the same participant code"
    for r, n in s["drop_reason"].value_counts().items():
        if r:
            log.append(f"{r}: {n}")
    s_ok = s[s["drop_reason"] == ""]
    t_ok = t[t["session_id"].isin(s_ok["session_id"])].merge(s_ok[["session_id", "pid"]].rename(columns={"pid": "pid_s"}), on="session_id")
    t_ok["pid"] = t_ok["pid_s"]
    return t_ok.drop(columns="pid_s"), s, log


E_SHORT_SIDE_MIN = 600     # E: online sessions with a shorter screen side below this (CSS px) were taken on a phone


def screen_short_side(v):
    """Shorter side of a "WxH" screen value in CSS px; NaN if missing or unreadable."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    m = re.fullmatch(r"\s*(\d+)\s*[xX×]\s*(\d+)\s*", str(v))
    if not m or int(m.group(1)) == 0 or int(m.group(2)) == 0:
        return np.nan
    return float(min(int(m.group(1)), int(m.group(2))))


def screen(t, s):
    scr_val = s.set_index("pid")["screen"] if "screen" in s else pd.Series(dtype=object)
    modes = s.set_index("pid")["mode"] if "mode" in s else pd.Series(dtype=object)
    hearing = s.set_index("pid")["post_hearing_problem"] if "post_hearing_problem" in s else pd.Series(dtype=object)
    prior = s.set_index("pid")["post_prior_participation"] if "post_prior_participation" in s else pd.Series(dtype=object)
    rows = []
    for pid, g in t.groupby("pid"):
        hid = g[g["hidden"] == 1]
        a_fails = int((hid["q2"] <= A_Q2_MAX).sum())
        c = g[(g["seat"] == "C") & (g["hidden"] == 0)].pivot_table(index="file", columns="rep", values=["q1", "q2", "q3"])
        diffs = []
        for q in ("q1", "q2", "q3"):
            if (q, 1) in c and (q, 2) in c:
                diffs += list((c[(q, 1)] - c[(q, 2)]).abs().dropna())
        b = float(np.mean(diffs)) if diffs else np.nan
        ex_a = len(hid) > 0 and a_fails >= A_MIN_FAILS
        ex_b = bool(b >= B_LIMIT) if not np.isnan(b) else False
        ex_c = str(hearing.get(pid, "")).lower() == "yes"        # eligibility: reported a hearing problem ("dk" = don't know is kept)
        ex_d = str(prior.get(pid, "")).lower() == "yes"          # repeat participation, self-reported (codes are random per session)
        mode = str(modes.get(pid, g["mode"].iloc[0] if "mode" in g else ""))
        side = screen_short_side(scr_val.get(pid, np.nan))
        ex_e = bool(mode == "online" and not np.isnan(side) and side < E_SHORT_SIDE_MIN)   # online on a phone; lab never; unreadable kept
        rows.append(dict(pid=pid, mode=mode, hidden_n=len(hid), A_fails=a_fails, B_mean_abs_diff=round(b, 3), hearing_problem=hearing.get(pid, ""),
                         prior_participation=prior.get(pid, ""), screen=scr_val.get(pid, ""), screen_short_side=side,
                         exclude_A=ex_a, exclude_B=ex_b, exclude_C=ex_c, exclude_D=ex_d, exclude_E=ex_e,
                         exclude=ex_a or ex_b or ex_c or ex_d or ex_e))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- planned contrasts
def listener_means(t, item):
    d = t[t["hidden"] == 0]
    return {
        "lv": d.pivot_table(index="pid", columns="level_ratio_db", values=item),
        "it": d.pivot_table(index="pid", columns="itdg_ms", values=item),
        "side_it": d[d["seat"].isin(["L", "R"])].pivot_table(index="pid", columns="itdg_ms", values=item),
        "cen_it": d[d["seat"] == "C"].pivot_table(index="pid", columns="itdg_ms", values=item),
        "hi_it": d[d["level_ratio_db"].isin([0, 6])].pivot_table(index="pid", columns="itdg_ms", values=item),
        "lo_it": d[d["level_ratio_db"].isin([-9, -6])].pivot_table(index="pid", columns="itdg_ms", values=item),
    }


def contrast_values(m):
    lv, it = m["lv"], m["it"]
    return {
        "H1: mean(-6,-3) vs +6 dB": (lv[-6] + lv[-3]) / 2 - lv[6],
        "-9 vs -6 dB (equivalence)": lv[-9] - lv[-6],
        "-6 vs -3 dB": lv[-6] - lv[-3],
        "-3 vs 0 dB": lv[-3] - lv[0],
        "0 vs +6 dB": lv[0] - lv[6],
        "ITDG 0 vs 20 ms": it[0] - it[20],
        "ITDG 0 vs 40 ms": it[0] - it[40],
        "ITDG 20 vs 40 ms": it[20] - it[40],
        "H2: ITDG x seat (20-0 ms, side - centre)": (m["side_it"][20] - m["side_it"][0]) - (m["cen_it"][20] - m["cen_it"][0]),
        "H2 (secondary): side seats, 20 vs mean(0,40) ms": m["side_it"][20] - (m["side_it"][0] + m["side_it"][40]) / 2,
        "Exploratory: ITDG x level (40-0 ms, 0/+6 - -9/-6 dB)": (m["hi_it"][40] - m["hi_it"][0]) - (m["lo_it"][40] - m["lo_it"][0]),
    }


FAMILY = {"H1: mean(-6,-3) vs +6 dB": "H1", "-6 vs -3 dB": "steps", "-3 vs 0 dB": "steps", "0 vs +6 dB": "steps",
          "ITDG 0 vs 20 ms": "itdg", "ITDG 0 vs 40 ms": "itdg", "ITDG 20 vs 40 ms": "itdg"}


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for k, i in enumerate(o):
        run = max(run, min(1, (len(p) - k) * p[i])); adj[i] = run
    return adj


def test_contrasts(t, items=ITEMS):
    rows = []
    for item in items:
        for name, v in contrast_values(listener_means(t, item)).items():
            v = v.dropna(); n = len(v); mean = v.mean(); sd = v.std(ddof=1); se = sd / np.sqrt(n)
            tc = stats.t.ppf(0.975, n - 1)
            r = dict(item=item, contrast=name, n=n, mean_diff=mean, ci_low=mean - tc * se, ci_high=mean + tc * se, d_z=mean / sd if sd > 0 else np.nan)
            if "equivalence" in name:
                t90 = stats.t.ppf(0.95, n - 1)
                p_lo = stats.t.sf((mean + TOST_BOUND) / se, n - 1); p_hi = stats.t.cdf((mean - TOST_BOUND) / se, n - 1)
                r.update(p=max(p_lo, p_hi), test=f"TOST +-{TOST_BOUND}", ci90_low=mean - t90 * se, ci90_high=mean + t90 * se)
            else:
                r.update(p=stats.ttest_1samp(v, 0).pvalue, test="t")
            rows.append(r)
    df = pd.DataFrame(rows)
    df["p_adj"] = df["p"]; df["adjust"] = "none"
    h1 = df["contrast"].str.startswith("H1:")
    df.loc[h1, "p_adj"] = holm(df.loc[h1, "p"]); df.loc[h1, "adjust"] = "Holm over Q1-Q3"
    st = df["contrast"].map(FAMILY) == "steps"
    df.loc[st, "p_adj"] = np.minimum(1, df.loc[st, "p"] * 4); df.loc[st, "adjust"] = "Bonferroni x4 (level steps)"
    for item in items:
        m = (df["item"] == item) & (df["contrast"].map(FAMILY) == "itdg")
        df.loc[m, "p_adj"] = holm(df.loc[m, "p"]); df.loc[m, "adjust"] = "Holm over ITDG pairs"
    df.loc[df["contrast"].str.startswith("Exploratory"), "adjust"] = "exploratory"
    return df


# ---------------------------------------------------------------- mixed model
def _sum_cols(x, levels, name):
    cols = {}
    for k in levels[:-1]:
        cols[f"{name}[{k}]"] = (x == k).astype(float) - (x == levels[-1]).astype(float)
    return pd.DataFrame(cols)


def _terms(d):
    """Sum-coded design columns per model term (level, ITDG, seat and their interactions)."""
    f = {"level": _sum_cols(d["level_ratio_db"], LEVELS, "lv"), "itdg": _sum_cols(d["itdg_ms"], ITDGS, "it"), "seat": _sum_cols(d["seat"], SEATS, "st")}
    terms = dict(f)
    for a, b in (("level", "itdg"), ("level", "seat"), ("itdg", "seat")):
        terms[f"{a} x {b}"] = pd.DataFrame({f"{x}:{y}": f[a][x] * f[b][y] for x in f[a] for y in f[b]})
    terms["level x itdg x seat"] = pd.DataFrame({f"{x}:{y}:{z}": f["level"][x] * f["itdg"][y] * f["seat"][z] for x in f["level"] for y in f["itdg"] for z in f["seat"]})
    return terms


def lmm(t, item):
    import statsmodels.api as sm
    d = t[t["hidden"] == 0].dropna(subset=[item]).reset_index(drop=True)
    terms = _terms(d)

    def fit(names):
        X = pd.concat([pd.Series(1.0, index=d.index, name="const")] + [terms[n] for n in names], axis=1)
        return sm.MixedLM(d[item].astype(float), X, groups=d["pid"]).fit(reml=False)
    full_names = list(terms)
    full = fit(full_names)
    rows = []
    for n in full_names:
        red = fit([m for m in full_names if m != n])
        lr = 2 * (full.llf - red.llf); df_ = terms[n].shape[1]
        rows.append(dict(item=item, term=n, df=df_, LR=lr, p=stats.chi2.sf(max(lr, 0), df_)))
    var_subj = float(full.cov_re.iloc[0, 0]); var_res = float(full.scale)
    return pd.DataFrame(rows), dict(item=item, listener_sd=np.sqrt(var_subj), residual_sd=np.sqrt(var_res), n_obs=len(d), converged=bool(full.converged))


def clmm_lrt(t, item):
    """Sensitivity analysis: the same fixed effects in a cumulative link mixed model (ordinal answers, logit link, random
    intercept per listener); likelihood-ratio test per term. Implementation and check against R ordinal::clmm: clmm.py."""
    from clmm import CLMM
    d = t[t["hidden"] == 0].dropna(subset=[item]).reset_index(drop=True)
    terms = _terms(d); names = list(terms)

    def fit(use, start=None):
        X = pd.concat([terms[n] for n in use], axis=1).to_numpy()
        return CLMM(d[item].astype(int).to_numpy(), X, d["pid"].to_numpy()).fit(start)
    full = fit(names)
    rows = []
    for n in names:
        red = fit([m for m in names if m != n])
        lr = 2 * (full.llf - red.llf); df_ = terms[n].shape[1]
        rows.append(dict(item=item, term=n, df=df_, LR=lr, p=stats.chi2.sf(max(lr, 0), df_), converged=full.converged and red.converged))
    return pd.DataFrame(rows), dict(item=item, listener_sd_logit=full.sigma, categories_used=len(full.cats), n_obs=len(d), converged=full.converged)


# ---------------------------------------------------------------- conditions that keep all three ratings above the midpoint
def valid_conditions(t):
    """Exploratory (fixed before data collection, 2026-11-28): a condition (seat x ITDG x level ratio) counts as one where
    direction, naturalness and stability are all kept when, for each of Q1-Q3, the lower bound of the 95 % CI of the mean over
    listeners (each listener's mean in that condition; centre seat = mean of its two repetitions) is above the scale
    midpoint 3. No correction for the 45 x 3 intervals: descriptive, not a test."""
    d = t[t["hidden"] == 0]
    rows = []
    for (seat, itdg, lv), g in d.groupby(["seat", "itdg_ms", "level_ratio_db"]):
        r = dict(seat=seat, itdg_ms=itdg, level_ratio_db=lv)
        ok = True
        for item in ITEMS:
            v = g.groupby("pid")[item].mean().dropna(); n = len(v)
            m = v.mean(); se = v.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
            lo = m - stats.t.ppf(0.975, n - 1) * se if n > 1 else np.nan
            r[f"{item}_mean"] = m; r[f"{item}_ci_low"] = lo
            ok = ok and bool(lo > 3)
        r["n"] = n; r["all_above_3"] = ok
        rows.append(r)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- Q1-Q3 merge rule (fixed before data collection, 2026-11-30)
def _spearman(a, b):
    a, b = pd.Series(a).astype(float), pd.Series(b).astype(float)
    ok = a.notna() & b.notna(); a, b = a[ok], b[ok]
    if len(a) < 3 or a.nunique() < 2 or b.nunique() < 2:   # undefined (e.g. one answer only): NaN, left out of the median
        return np.nan
    return stats.spearmanr(a, b).statistic


def merge_rule(t):
    """Per listener: r13 = Spearman(Q1, Q3) over the 60 trials without hidden references; r_retest_q1/q3 = Spearman between
    the two centre-seat repetitions (15 conditions, paired by file).
    Group level: m13 = median r13; g_q1, g_q3 = median of each retest correlation; r_ref = sqrt(g_q1 * g_q3), the geometric
    mean, because an observed correlation is attenuated by the reliabilities of both measures (Spearman, C. 1904, The
    American Journal of Psychology 15(1), 72-101, doi:10.2307/1412159). Only NaN (one answer value only) leaves a median; no
    listener is dropped for a retest correlation <= 0: with 15 conditions these are noisy and often <= 0, and dropping them
    would push the reference upwards (an earlier version did, 2026-11-30).
    Decision: g_q1 or g_q3 <= 0 or NaN -> "separate" (no reproducible condition effect on that item); else m13 >= r_ref ->
    "merge" (ties merge; the rule has no margin): the main tests are run once more on q13 = (q1 + q3) / 2, Q1/Q3 results
    stay; else "separate". No defined r13 at all -> "undetermined" (no extra analysis)."""
    d = t[t["hidden"] == 0]; rows = []
    for pid, g in d.groupby("pid"):
        r = dict(pid=pid, r13=_spearman(g["q1"], g["q3"]))
        c = g[g["seat"] == "C"].pivot_table(index="file", columns="rep", values=["q1", "q3"])
        for it in ("q1", "q3"):
            r[f"r_retest_{it}"] = _spearman(c[(it, 1)], c[(it, 2)]) if (it, 1) in c and (it, 2) in c else np.nan
        rows.append(r)
    df = pd.DataFrame(rows, columns=["pid", "r13", "r_retest_q1", "r_retest_q3"])
    m13, g1, g3 = df["r13"].median(), df["r_retest_q1"].median(), df["r_retest_q3"].median()
    n13, n1, n3 = (int(df[c].notna().sum()) for c in ("r13", "r_retest_q1", "r_retest_q3"))
    ok_ref = pd.notna(g1) and pd.notna(g3) and g1 > 0 and g3 > 0
    r_ref = float(np.sqrt(g1 * g3)) if ok_ref else np.nan
    if n13 == 0:
        decision = "undetermined"
    elif not ok_ref:
        decision = "separate"
    else:
        decision = "merge" if m13 >= r_ref else "separate"
    info = dict(m13=m13, n_r13=n13, g_q1=g1, n_q1=n1, g_q3=g3, n_q3=n3, r_ref=r_ref, decision=decision)
    return df, info


MAIN_TESTS = ["H1: mean(-6,-3) vs +6 dB", "-9 vs -6 dB (equivalence)", "-6 vs -3 dB", "-3 vs 0 dB", "0 vs +6 dB",
              "ITDG 0 vs 20 ms", "ITDG 0 vs 40 ms", "ITDG 20 vs 40 ms", "H2: ITDG x seat (20-0 ms, side - centre)"]
PROFILE = ["ITDG 0 vs 20 ms", "ITDG 0 vs 40 ms", "ITDG 20 vs 40 ms", "H2: ITDG x seat (20-0 ms, side - centre)"]


def q13_tests(t):
    t = t.copy(); t["q13"] = (t["q1"] + t["q3"]) / 2
    r = test_contrasts(t, items={"q13": "Q13 (mean of Q1 and Q3)"})
    r = r[r["contrast"].isin(MAIN_TESTS)].copy()
    r.loc[r["contrast"].str.startswith("H1:"), "adjust"] = "none (one merged item)"
    return r


def profile_q1_minus_q3(t):
    """Exploratory: do Q1 and Q3 respond to the conditions in the same way? Per listener, (contrast on Q1) - (contrast on Q3)
    for the three ITDG pairs and H2; mean and 95 % CI only (no test, no correction)."""
    c1, c3 = contrast_values(listener_means(t, "q1")), contrast_values(listener_means(t, "q3"))
    rows = []
    for name in PROFILE:
        v = (c1[name] - c3[name]).dropna(); n = len(v); m = v.mean()
        se = v.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan; tc = stats.t.ppf(0.975, n - 1) if n > 1 else np.nan
        rows.append(dict(contrast=name, n=n, q1_minus_q3=m, ci_low=m - tc * se, ci_high=m + tc * se, note="exploratory"))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- data quality
def quality(t, s):
    q = {}
    hid = t[t["hidden"] == 1]
    q["hidden"] = hid.groupby("seat")[["q1", "q2", "q3"]].mean().round(2)
    q["q1_hard_rate"] = t.groupby("pid")["q1_hard"].mean().describe().round(3)
    c = t[(t["seat"] == "C") & (t["hidden"] == 0)]
    rr = []
    for pid, g in c.groupby("pid"):
        p = g.pivot_table(index="file", columns="rep", values=["q1", "q2", "q3"])
        for it in ITEMS:
            if (it, 1) in p and (it, 2) in p:
                a, b = p[(it, 1)], p[(it, 2)]
                rho = stats.spearmanr(a, b).statistic if a.nunique() > 1 and b.nunique() > 1 else np.nan
                rr.append(dict(pid=pid, item=it, mean_abs_diff=(a - b).abs().mean(), spearman=rho))
    rr = pd.DataFrame(rr)
    q["retest"] = rr.groupby("item")[["mean_abs_diff", "spearman"]].median().round(3) if len(rr) else pd.DataFrame()
    sep = []                                              # descriptive only; the Q1-Q3 decision is merge_rule()
    for pid, g in t[t["hidden"] == 0].groupby("pid"):
        for a, b in (("q1", "q2"), ("q2", "q3")):
            r = _spearman(g[a], g[b])
            if pd.notna(r):
                sep.append(dict(pair=f"{a}-{b}", r=r))
    q["item_correlation_q2"] = pd.DataFrame(sep).groupby("pair")["r"].describe()[["count", "25%", "50%", "75%"]].round(2) if sep else pd.DataFrame()
    # from consent, not from page start: a session can be opened (language chosen) long before the participant arrives and then resumed
    t0 = s["consent_at"].fillna(s["started_at"]) if "consent_at" in s else s["started_at"]
    dur = (s["finished_at"] - t0).dt.total_seconds() / 60 if "finished_at" in s else pd.Series(dtype=float)
    q["duration_min"] = dur.describe().round(1)
    q["listen_s"] = t["listen_s"].describe().round(2)
    q["quiz_attempts"] = s["quiz_attempts"].value_counts().sort_index() if "quiz_attempts" in s else pd.Series(dtype=int)
    for col in ("post_hearing_problem", "post_prior_participation", "post_fatigue", "post_q1q3_difficult"):
        if col in s:
            q[col] = s[col].value_counts(dropna=False).sort_index()
    if "post_experience_years" in s:
        q["post_experience_years"] = pd.to_numeric(s["post_experience_years"], errors="coerce").describe().round(1)
    if "volume_system" in s:
        vs = pd.to_numeric(s["volume_system"], errors="coerce"); ve = pd.to_numeric(s.get("volume_system_end"), errors="coerce")
        q["volume_mac"] = pd.Series({"n": int(vs.notna().sum()), "min": vs.min(), "median": vs.median(), "max": vs.max(), "changed_during_session": int(((ve - vs).abs() > 0).sum())})
    return q


# ---------------------------------------------------------------- figures
INK, INK2, GRID, BASE, SURF = "#191919", "#666666", "#e8e8e8", "#c2c2c2", "#ffffff"
SERIES = {0: "#257de0", 20: "#f47230", 40: "#00b894"}            # validated 3-slot categorical set (dataviz reference palette)


def _style(ax):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(BASE)
    ax.tick_params(colors=INK2, labelsize=8, length=0)
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)


def fig_means(t, path, title):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    d = t[t["hidden"] == 0]
    pm = d.groupby(["pid", "seat", "itdg_ms", "level_ratio_db"])[list(ITEMS)].mean().reset_index()
    fig, axes = plt.subplots(3, 3, figsize=(10.5, 8.6), sharex=True, sharey=True, facecolor=SURF)
    off = {0: -0.45, 20: 0, 40: 0.45}
    for i, item in enumerate(ITEMS):
        for j, seat in enumerate(SEATS):
            ax = axes[i, j]; _style(ax)
            g = pm[pm["seat"] == seat]; ends = []
            for it in ITDGS:
                h = g[g["itdg_ms"] == it].groupby("level_ratio_db")[item]
                mu, se, n = h.mean(), h.std(ddof=1) / np.sqrt(h.count()), h.count()
                ci = se * stats.t.ppf(0.975, n - 1)
                x = np.array(mu.index, float) + off[it]
                ax.plot(x, mu.values, color=SERIES[it], lw=2, zorder=3)
                ax.errorbar(x, mu.values, yerr=ci.values, fmt="none", ecolor=SERIES[it], elinewidth=1.4, capsize=0, zorder=3)
                ax.scatter(x, mu.values, s=42, color=SERIES[it], edgecolor=SURF, linewidth=1.5, zorder=4)
                if i == 0 and j == 2:
                    ends.append([mu.values[-1], it, x[-1]])
            if ends:                                   # direct labels at the line ends, pushed apart so they never overlap
                ends.sort(); gap = 0.28
                for k in range(1, len(ends)):
                    ends[k][0] = max(ends[k][0], ends[k - 1][0] + gap)
                for yy, it, xx in ends:
                    ax.annotate(f"{it} ms", (7.0, yy), xytext=(0, 0), textcoords="offset points", va="center", fontsize=8, color=INK, annotation_clip=False)
            ax.set_xlim(-10.2, 6.9 if not (i == 0 and j == 2) else 6.9)
            ax.set_ylim(0.8, 5.2); ax.set_yticks([1, 2, 3, 4, 5]); ax.set_xticks(LEVELS); ax.set_xticklabels(["−9", "−6", "−3", "0", "+6"])
            if i == 0:
                ax.set_title({"L": "Left seat", "C": "Centre seat", "R": "Right seat"}[seat], fontsize=10, color=INK, loc="left")
            if j == 0:
                ax.set_ylabel(ITEMS[item] + "\n(1–5, mean ± 95% CI)", fontsize=9, color=INK2)
            if i == 2:
                ax.set_xlabel("PA level re. direct sound (dB)", fontsize=9, color=INK2)
    handles = [plt.Line2D([], [], color=SERIES[it], lw=2, marker="o", ms=6, mec=SURF, label=f"ITDG {it} ms") for it in ITDGS]
    fig.legend(handles=handles, loc="upper right", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.98, 0.995))
    fig.suptitle(title, x=0.02, ha="left", fontsize=12, color=INK)
    fig.text(0.02, 0.005, "Points: mean of listener means; whiskers: 95% CI across listeners. Hidden references excluded. Points offset by ITDG for legibility.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96)); fig.savefig(path, dpi=160); fig.savefig(path.replace(".png", ".svg")); plt.close(fig)


def fig_contrasts(df, path, title):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    names = list(dict.fromkeys(df["contrast"]))
    fig, axes = plt.subplots(1, 3, figsize=(12, 5.4), sharey=True, sharex=True, facecolor=SURF)
    y = np.arange(len(names))[::-1]
    for k, item in enumerate(ITEMS):
        ax = axes[k]; _style(ax); ax.grid(axis="x", color=GRID, lw=0.8); ax.grid(axis="y", visible=False)
        g = df[df["item"] == item].set_index("contrast").loc[names]
        ax.axvline(0, color=BASE, lw=1)
        eq = names.index("-9 vs -6 dB (equivalence)")
        ax.plot([-TOST_BOUND, TOST_BOUND], [y[eq], y[eq]], color=GRID, lw=9, solid_capstyle="butt", zorder=1)
        lo = g["ci_low"].copy(); hi = g["ci_high"].copy()
        lo.iloc[eq] = g["ci90_low"].iloc[eq]; hi.iloc[eq] = g["ci90_high"].iloc[eq]          # TOST decides on the 90% CI
        ax.hlines(y, lo, hi, color="#257de0", lw=1.6, zorder=2)
        for name_ in ("-9 vs -6 dB (equivalence)", "ITDG 0 vs 20 ms", "H2: ITDG x seat (20-0 ms, side - centre)", "Exploratory: ITDG x level (40-0 ms, 0/+6 - -9/-6 dB)"):
            ax.axhline(y[names.index(name_)] + 0.5, color=GRID, lw=0.8, zorder=0)
        ax.scatter(g["mean_diff"], y, s=42, color="#257de0", edgecolor=SURF, linewidth=1.5, zorder=3)
        ax.set_title(ITEMS[item], fontsize=10, color=INK, loc="left")
        ax.set_xlabel("difference in answer points", fontsize=8.5, color=INK2)
    axes[0].set_yticks(y); axes[0].set_yticklabels(names, fontsize=8, color=INK)
    fig.suptitle(title, x=0.02, ha="left", fontsize=12, color=INK)
    fig.text(0.02, 0.01, f"Each listener's contrast of mean answers; positive = the first-named condition rated higher. −9 vs −6 row: 90% CI against the equivalence bounds ±{TOST_BOUND} (grey band); other rows: 95% CI.", fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(path, dpi=160); fig.savefig(path.replace(".png", ".svg")); plt.close(fig)


# ---------------------------------------------------------------- report
def md_table(df, floatfmt=3):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == "f":
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else (str(int(v)) if float(v).is_integer() and abs(v) < 1e6 else (f"{v:.{floatfmt}f}" if abs(v) >= 0.001 else f"{v:.1e}")))
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.astype(str).values]
    return "\n".join(out)


def pstr(p):
    return "< .001" if p < 0.001 else f"{p:.3f}"


def analyse_set(t, label, out, tag):
    res = test_contrasts(t)
    res.to_csv(os.path.join(out, f"contrasts_{tag}.csv"), index=False)
    lm_rows, lm_info = [], []
    for item in ITEMS:
        a, b = lmm(t, item); lm_rows.append(a); lm_info.append(b)
    lm = pd.concat(lm_rows); lm.to_csv(os.path.join(out, f"lmm_lrt_{tag}.csv"), index=False)
    cl_rows, cl_info = [], []
    for item in ITEMS:
        a, b = clmm_lrt(t, item); cl_rows.append(a); cl_info.append(b)
    cl = pd.concat(cl_rows); cl.to_csv(os.path.join(out, f"clmm_lrt_{tag}.csv"), index=False)
    vc = valid_conditions(t); vc.to_csv(os.path.join(out, f"valid_conditions_{tag}.csv"), index=False)
    mr, mr_info = merge_rule(t); mr.to_csv(os.path.join(out, f"merge_rule_{tag}.csv"), index=False)
    pd.DataFrame([mr_info]).to_csv(os.path.join(out, f"merge_decision_{tag}.csv"), index=False)
    q13 = q13_tests(t) if mr_info["decision"] == "merge" else pd.DataFrame()
    if len(q13):
        q13.to_csv(os.path.join(out, f"contrasts_q13_{tag}.csv"), index=False)
    prof = profile_q1_minus_q3(t); prof.to_csv(os.path.join(out, f"profile_q1_minus_q3_{tag}.csv"), index=False)
    return res, lm, pd.DataFrame(lm_info), cl, pd.DataFrame(cl_info), vc, (mr, mr_info, q13, prof)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sheet", nargs=2, metavar=("TRIALS_CSV", "SESSIONS_CSV"))
    g.add_argument("--json", nargs="+")
    ap.add_argument("--out", default="analysis_out")
    ap.add_argument("--version", default="pilot2-1.4", help="site version to analyse ('' = all)")
    ap.add_argument("--since", default="", metavar="YYYY-MM-DD", help="first day of data collection for the main experiment; "
                    "earlier sessions, i.e. function checks, are dropped. Participant codes are assigned and cannot be typed, so "
                    "test runs cannot be marked by their code: give this date for real data.")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t, s = load.from_sheet(*a.sheet) if a.sheet else load.from_json(a.json)
    simulated = bool(s["simulated"].any())
    t_ok, s_all, log = clean(t, s, a.version, a.since)
    if not a.since and not simulated:
        print("warning: --since not given; function-check sessions from before data collection are not dropped", file=sys.stderr)
    s_all.to_csv(os.path.join(a.out, "sessions_all.csv"), index=False)
    for mode in ("lab", "online"):
        tm = t_ok[t_ok["mode"] == mode]
        if tm["pid"].nunique() < 3:
            continue
        sm_ = s_all[(s_all["mode"] == mode) & (s_all["drop_reason"] == "")]
        scr = screen(tm, sm_); scr.to_csv(os.path.join(a.out, f"screening_{mode}.csv"), index=False)
        # Q2 reasons (v0.4): kept as written, all listeners, for the later classification (comb filter coloration, post-echoes, ...);
        # not used in any test
        rcols = [c for c in ("pid", "seat", "rep", "file", "hidden", "itdg_ms", "level_ratio_db", "q2", "q2_reason") if c in tm]
        tm[tm["q2_reason"].astype(str).str.strip() != ""][rcols].to_csv(os.path.join(a.out, f"q2_reasons_{mode}.csv"), index=False)
        kept = scr.loc[~scr["exclude"], "pid"]
        t_main = tm[tm["pid"].isin(kept)]
        res, lm, info, cl, cl_info, vc, mg = analyse_set(t_main, "after exclusions", a.out, f"{mode}_main")
        res_all, lm_all, _, cl_all, _, _, mg_all = analyse_set(tm, "all listeners", a.out, f"{mode}_all")
        fig_means(t_main, os.path.join(a.out, f"fig_means_{mode}.png"), f"Pilot 2, {mode}: mean answers by seat, level ratio and ITDG (n = {t_main['pid'].nunique()})")
        fig_contrasts(res, os.path.join(a.out, f"fig_contrasts_{mode}.png"), f"Pilot 2, {mode}: planned contrasts (n = {t_main['pid'].nunique()})")
        q = quality(tm, sm_)
        write_report(a.out, mode, simulated, log, s_all, scr, res, res_all, lm, lm_all, info, q, t_main, cl, cl_info, vc, mg, mg_all)
    print("done ->", a.out)


def write_report(out, mode, simulated, log, s_all, scr, res, res_all, lm, lm_all, info, q, t_main, cl, cl_info, vc, mg, mg_all):
    L = []
    L.append(f"# 2차 파일럿 분석 결과 — {'대면(lab)' if mode == 'lab' else '온라인(online)'}")
    if simulated:
        L.append("\n> **모의 데이터입니다.** `analysis/simulate.py`가 가정한 효과로 만든 시험용 값이며 지각 결과가 아닙니다. 분석 코드가 제대로 도는지 확인하는 용도입니다.")
    L.append("\n생성: `analysis/run_analysis.py`. 대면과 온라인은 따로 분석한다(대면 = 주 데이터).")
    L.append("\n## 1. 데이터와 제외")
    n_ses = len(s_all[s_all["mode"] == mode]); n_ok = scr.shape[0]; n_ex = int(scr["exclude"].sum())
    L.append(f"- 수신 세션 {n_ses}개 → 분석 대상 완료 세션 {n_ok}명. 정리 사유(전체 모드): " + ("; ".join(log) if log else "없음"))
    L.append(f"- 사전 확정 제외 기준: A(숨은 기준음 4개 중 2개 이상 Q2 ≤ 2) {int(scr['exclude_A'].sum())}명, B(C석 재검사 평균 절대차 ≥ 1.6) {int(scr['exclude_B'].sum())}명, C(참여 조건: 사후 질문에서 청각 이상 \"있음\") {int(scr['exclude_C'].sum())}명, D(중복 참여: 전에 참여했다고 답함) {int(scr['exclude_D'].sum())}명, E(온라인 휴대폰: 화면 짧은 변 < 600 px) {int(scr['exclude_E'].sum())}명, 합계 {n_ex}명(중복 제외) → **주 분석 {n_ok - n_ex}명**.")
    if mode == "online":
        n_unread = int(scr["screen_short_side"].isna().sum())
        L.append(f"- E: `screen` 값이 없거나 읽을 수 없는 온라인 세션 {n_unread}개는 E로 제외하지 않았다(기기를 판정할 수 없음).")
    L.append("- 전체 표본(제외 전) 결과는 4절 민감도 분석에 함께 제시한다.")
    L.append("\n## 2. 계획된 대비 (주 분석)")
    L.append("참가자마다 조건 평균의 차이를 구하고 참가자들에 걸쳐 단일표본 t검정. 효과 = 응답 점수 차(1–5 척도), 95% CI, d_z. 양수 = 앞에 적은 조건이 더 높게 평가됨.")
    show = res.copy()
    show["result"] = [pstr(p) for p in show["p_adj"]]
    show = show[["item", "contrast", "n", "mean_diff", "ci_low", "ci_high", "d_z", "p", "result", "adjust"]].rename(columns={"result": "p_adj"})
    show["p"] = show["p"].map(pstr)
    for item, name in ITEMS.items():
        L.append(f"\n### {name}\n")
        L.append(md_table(show[show["item"] == item].drop(columns="item"), 2))
    eq = res[res["contrast"].str.contains("equivalence")]
    L.append("\n−9 vs −6 dB 동등성(TOST, ±0.3점): " + "; ".join(f"{ITEMS[r.item]} 90% CI [{r.ci90_low:.2f}, {r.ci90_high:.2f}], p = {pstr(r.p)}" for r in eq.itertuples()))
    L.append("\n![contrasts](fig_contrasts_%s.png)" % mode)
    L.append("\n## 3. 조건별 평균")
    L.append("![means](fig_means_%s.png)")
    L[-1] = L[-1] % mode
    tab = t_main[t_main["hidden"] == 0].groupby(["seat", "itdg_ms", "level_ratio_db"])[list(ITEMS)].mean().round(2).reset_index()
    L.append("\n<details><summary>표로 보기 (좌석 × ITDG × 레벨비, 응답 평균)</summary>\n\n" + md_table(tab, 2) + "\n\n</details>")
    L.append("\n### 2.1 Q1·Q3 통합 규칙 (데이터 수집 전 확정, 2026-11-30)")
    L.append("참가자마다 r13 = 숨은 기준음을 뺀 60시행에서 Q1과 Q3의 Spearman 상관, r_retest_q1·r_retest_q3 = C석 1·2회차(15조건, 같은 파일끼리)의 Spearman 상관. 집단 수준에서 m13 = r13의 참가자 중앙값, g_q1·g_q3 = 각 재검사 상관의 참가자 중앙값, r_ref = √(g_q1 · g_q3)(관측 상관은 두 측정의 신뢰도에 의해 함께 감쇠하므로 두 문항의 신뢰도를 모두 반영: Spearman, 1904, *The American Journal of Psychology* 15(1), 72–101, doi:10.2307/1412159). 응답이 한 값뿐이라 정의되지 않는 값(NaN)만 해당 중앙값에서 빼고, 0 이하인 참가자는 빼지 않는다(15조건 재검사 상관은 잡음이 커 0 이하가 많고, 빼면 기준값이 위로 치우친다). **판정:** g_q1 또는 g_q3가 0 이하이면 분리(그 문항에 재현되는 조건 효과가 없음). 아니면 m13 ≥ r_ref이면 통합: q13 = (q1 + q3) / 2로 주 검정(H1, 레벨 인접 단계, −9/−6 동등성, ITDG 쌍, H2)을 한 번 더 하고 Q1·Q3 개별 결과는 그대로 둔다. 아니면 분리.")
    rows = []
    for lab, (mr_, mi_, _, _) in (("주 분석(제외 후)", mg), ("전체 표본(제외 전)", mg_all)):
        rows.append({"표본": lab, "m13": mi_["m13"], "n (r13)": mi_["n_r13"], "g_q1": mi_["g_q1"], "n (q1)": mi_["n_q1"], "g_q3": mi_["g_q3"], "n (q3)": mi_["n_q3"], "r_ref": mi_["r_ref"],
                     "판정": {"merge": "통합(merge)", "separate": "분리(separate)"}.get(mi_["decision"], "판정 불가(undetermined)")})
    L.append(md_table(pd.DataFrame(rows), 3))
    mr, mi, q13, prof = mg
    L.append("\n여유폭이 없는 규칙이라 두 값이 같으면 통합으로 판정하며, m13과 r_ref가 가까우면 판정이 표본 구성에 따라 흔들릴 수 있다.")
    if mi["decision"] == "undetermined":
        L.append("\n**요약:** 정의되는 r13이 하나도 없어 판정할 수 없다. q13 분석은 하지 않는다.")
    elif mi["decision"] == "merge":
        L.append("\n**요약:** 주 분석 표본에서 Q1·Q3의 문항 간 상관(m13)이 재검사 신뢰도 기준(r_ref) 이상이므로, 두 문항을 측정 오차를 넘어 구별할 근거가 없다. q13 결과를 Q1·Q3 개별 결과와 함께 제시한다.")
        sh = q13.copy(); sh["p_adj"] = sh["p_adj"].map(pstr); sh["p"] = sh["p"].map(pstr)
        L.append("\n**q13 = (Q1 + Q3) / 2**\n\n" + md_table(sh[["contrast", "n", "mean_diff", "ci_low", "ci_high", "d_z", "p", "p_adj", "adjust"]], 2))
    else:
        why = "g_q1 또는 g_q3가 0 이하라 그 문항에 재현되는 조건 효과가 없으므로" if not (pd.notna(mi["r_ref"])) else "Q1·Q3의 문항 간 상관(m13)이 재검사 신뢰도 기준(r_ref)보다 낮으므로, 두 문항은 측정 오차를 넘어 서로 다른 정보를 담고 있다고 보고"
        L.append(f"\n**요약:** 주 분석 표본에서 {why} 따로 분석한다(q13 분석 없음).")
    if mg_all[1]["decision"] != mi["decision"]:
        L.append("\n제외 전 전체 표본에서는 판정이 다르다(위 표). 주 판정은 제외 후 표본을 따른다.")
    L.append("\n참가자별 값: `merge_rule_%s_main.csv`." % mode)
    L.append("\n### 2.2 Q1과 Q3의 조건 효과 모양 (탐색적)")
    L.append("참가자마다 (Q1의 대비) − (Q3의 대비). 0에 가까우면 두 문항이 그 조건 변화에 같은 크기로 반응한 것이다. 평균과 95% CI만 보고하며 검정·다중성 보정은 하지 않는다.")
    L.append(md_table(prof, 2))
    L.append("\n## 4. 민감도 분석: 제외 전 전체 표본")
    cmp_ = res[["item", "contrast", "mean_diff", "p_adj"]].merge(res_all[["item", "contrast", "mean_diff", "p_adj"]], on=["item", "contrast"], suffixes=("_main", "_all"))
    cmp_["p_adj_main"] = cmp_["p_adj_main"].map(pstr); cmp_["p_adj_all"] = cmp_["p_adj_all"].map(pstr)
    L.append(md_table(cmp_, 2))
    L.append("\n## 5. 선형혼합모형 (보조)")
    L.append("응답 ~ 레벨비 × ITDG × 좌석(합 부호화) + 참가자 무작위 절편, 최대우도. 각 항을 빼고 우도비 검정(유형 III). 응답은 5단계 순서형이라 근사 분석이며, 주 추론은 2절의 대비다.")
    lmx = lm.copy(); lmx["p"] = lmx["p"].map(pstr)
    L.append(md_table(lmx, 2))
    L.append("\n" + md_table(info, 3))
    L.append("\n### 5.1 누적 링크 혼합모형 (민감도 분석)")
    L.append("같은 고정효과를 순서형 응답 모형(누적 로짓, 참가자 무작위 절편, Gauss–Hermite 100점, 최대우도)으로 다시 적합하고 항별 우도비 검정. 응답을 숫자가 아니라 순서 범주로 다뤄도 결론이 같은지 본다. 구현은 R ordinal::clmm과 대조했다(`analysis/clmm.py`).")
    j = lm[["item", "term", "p"]].merge(cl[["item", "term", "LR", "p"]], on=["item", "term"], suffixes=("_lmm", "_clmm"))
    j["same_at_.05"] = (j["p_lmm"] < 0.05) == (j["p_clmm"] < 0.05)
    j["p_lmm"] = j["p_lmm"].map(pstr); j["p_clmm"] = j["p_clmm"].map(pstr)
    L.append(md_table(j, 2))
    diff = j[~j["same_at_.05"]]
    L.append("\n" + ("두 모형의 .05 기준 판정이 모든 항에서 같다." if diff.empty else "**판정이 다른 항:** " + "; ".join(f"{ITEMS[r.item]} {r.term}" for r in diff.itertuples()) + ". 이 항의 해석은 조심한다."))
    L.append("\n" + md_table(cl_info, 3))
    L.append("\n### 5.2 세 평가가 모두 유지되는 조건 (탐색적)")
    L.append("조건마다 Q1–Q3 각각의 참가자 평균 95% CI 하한이 척도 중앙값 3보다 크면 ✓ (데이터 수집 전 규칙, 2026-11-28). 45조건 × 3문항에 다중성 보정을 하지 않은 기술 통계이며 검정이 아니다.")
    for seat in SEATS:
        v = vc[vc["seat"] == seat].pivot_table(index="itdg_ms", columns="level_ratio_db", values="all_above_3", aggfunc="first")
        v = v.reindex(index=ITDGS, columns=LEVELS).apply(lambda col: col.map(lambda b: "✓" if b is True else "·"))
        v.index = [f"{i} ms" for i in v.index]; v.columns = [f"{c:+d} dB" if c else "0 dB" for c in v.columns]
        L.append(f"\n**{seat}석** (행 = ITDG, 열 = 레벨비)\n\n" + md_table(v.reset_index().rename(columns={"index": "ITDG"}), 2))
    L.append("\n## 6. 데이터 품질")
    for k, v in q.items():
        if isinstance(v, (pd.DataFrame, pd.Series)) and len(v):
            L.append(f"\n**{k}**\n\n" + md_table(v.reset_index() if isinstance(v, pd.Series) else v.reset_index(), 3))
    L.append("\n- `post_hearing_problem` = yes는 기준 C로 주 분석에서 제외했다(2026-11-28, 데이터 수집 전 결정). \"모르겠다\"는 참여 조건 위반이 아니므로 포함했다.")
    L.append("- D(중복 참여): 사후 질문에서 이 실험(동작 확인 포함)에 전에 참여했다고 답한 세션. 코드가 세션마다 무작위라 자기 보고에 의존하며, 신고하지 않은 재참여는 걸러지지 않는다(2026-11-29, 데이터 수집 전 결정).")
    L.append("- E(온라인 기기): 온라인은 컴퓨터로만 받으므로, 세션 기록의 `screen`(CSS px)의 짧은 변이 600 미만인 온라인 세션(휴대폰, 가로로 돌린 경우 포함)을 제외했다. 대면 세션에는 적용하지 않는다. 값이 없거나 읽을 수 없으면 제외하지 않고 수만 적는다(2026-12-01, 데이터 수집 전 결정).")
    L.append("- retest: C석 1·2회차 15조건의 평균 절대차와 Spearman 상관(참가자별 값의 중앙값). item_correlation_q2: 참가자 안에서 Q2와 다른 문항의 Spearman 상관(기술 통계). Q1·Q3의 통합 여부는 2.1절의 규칙으로 판정한다.")
    L.append("\n## 7. 해석할 때 주의")
    L.append("- 결과는 BRAS CR3 시뮬레이션 BRIR, 한 곡(모차르트 아리아), 가정한 PA 위치, 범용 HRTF(KU100) 조건의 헤드폰 청취에 한정된다. 실제 홀 PA 조건에서 검증된 결과가 아니다.")
    L.append("- 측면석은 조건당 참가자 1응답이라 좌석 관련 효과의 정밀도는 참가자 수에 달려 있다.")
    L.append("- 레벨비 효과에는 전체 음량 변화가 섞여 있다(직접음 고정, PA만 조절한 설계).")
    open(os.path.join(out, f"report_{mode}.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
