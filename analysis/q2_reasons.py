"""Classification of the reasons written for Question 2 = 1 or 2 (column q2_reason, since pilot2-1.1). Rule fixed for the OSF
pre-registration (2026-12-04):
- every reason attached to a Q2 score of 1 or 2 is coded with the fixed list in q2_codes.py (several codes allowed);
- one coder, the experimenter, codes all of them blind to condition, seat and participant (export gives neutral ids in
  random order; key.csv is not opened until the first coding and the recoding are both finished);
- at least two weeks after finishing, the same coder codes a random 20 % again (at least 30, all if fewer than 30) without
  looking at the first coding;
- per code, Cohen's kappa (present / absent) and percent agreement between the two codings (intra-coder agreement) are
  reported; codes with kappa < 0.60 are reported as frequencies only, not interpreted by condition;
- the first coding is final; differences in the recoding are not corrected (no consensus step), only reported as agreement;
  results are code frequencies per seat x ITDG x level ratio, with no tests.
Sessions are those of the main analysis: load.py, clean() and exclusion criteria A-E of run_analysis.py, unchanged.

  python analysis/q2_reasons.py export --sheet trials.csv sessions.csv --since 2026-12-14 --seed 20261214 --out q2c/
      -> q2c/code.csv (first coding: all reasons), q2c/recode.csv (recoding: subset, own order), q2c/coding_guide.txt
         q2c/key.csv (id -> session, trial, condition: not opened before both codings are done), q2c/export_info.json
  python analysis/q2_reasons.py agree q2c/code_done.csv q2c/recode_done.csv --out q2c/
      -> q2c/agreement.csv (per code: n, both 1, both 0, only first, only recode, percent agreement, kappa, interpret),
         q2c/disagreements.csv; warns (does not stop) if the recoding looks less than two weeks after the first coding
  python analysis/q2_reasons.py tally q2c/code_done.csv q2c/key.csv --agreement q2c/agreement.csv --out q2c/
      -> q2c/tally_<mode>.csv and q2c/tally.md: code counts per mode x seat x ITDG x level ratio (hidden references apart)
"""
import argparse, json, math, os, sys, datetime
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import load
from run_analysis import clean, screen
from q2_codes import CODES, COLS, NAME, KAPPA_MIN, RECODE_FRACTION, RECODE_MIN, RECODE_MIN_DAYS, guide_text


def _main_sample(a):
    """Trials of the sessions used in the main analysis (after clean() and exclusions A-E), per mode."""
    t, s = load.from_sheet(*a.sheet) if a.sheet else load.from_json(a.json)
    t_ok, s_all, log = clean(t, s, a.version, a.since)
    parts, info = [], {"clean": log}
    for mode in ("lab", "online"):
        tm = t_ok[t_ok["mode"] == mode]
        if tm.empty:
            continue
        sm_ = s_all[(s_all["mode"] == mode) & (s_all["drop_reason"] == "")]
        scr = screen(tm, sm_)
        kept = set(scr.loc[~scr["exclude"], "pid"]) if not a.all_listeners else set(scr["pid"])
        info[mode] = dict(listeners=int(scr["pid"].nunique()), excluded=int(scr["exclude"].sum()), used=len(kept))
        parts.append(tm[tm["pid"].isin(kept)])
    return (pd.concat(parts) if parts else t_ok.iloc[0:0]), s_all, info


def export(a):
    t, s_all, info = _main_sample(a)
    r = t[(t["q2"] <= 2) & (t["q2_reason"].astype(str).str.strip() != "")].copy()
    missing = int(((t["q2"] <= 2) & (t["q2_reason"].astype(str).str.strip() == "")).sum())   # should be 0 from v0.4 on
    rng = np.random.default_rng(a.seed)
    r = r.iloc[rng.permutation(len(r))].reset_index(drop=True)
    r["id"] = [f"R{i + 1:03d}" if len(r) < 1000 else f"R{i + 1:04d}" for i in range(len(r))]
    os.makedirs(a.out, exist_ok=True)
    sheet = pd.DataFrame({"id": r["id"], "reason": r["q2_reason"].astype(str).str.strip()})
    for c in COLS:
        sheet[c] = ""
    sheet.to_csv(os.path.join(a.out, "code.csv"), index=False, encoding="utf-8-sig")       # -sig: opens correctly in Excel
    n2 = len(r) if len(r) <= RECODE_MIN else max(RECODE_MIN, math.ceil(RECODE_FRACTION * len(r)))
    pick = np.sort(rng.choice(len(r), size=n2, replace=False)) if n2 < len(r) else np.arange(len(r))
    sub = sheet.iloc[pick]
    sub = sub.iloc[rng.permutation(len(sub))]           # own random order, so the recoding does not follow the first coding
    sub.to_csv(os.path.join(a.out, "recode.csv"), index=False, encoding="utf-8-sig")
    lang = s_all.set_index("session_id")["lang"] if "lang" in s_all else pd.Series(dtype=object)
    key = r[["id", "session_id", "pid", "mode", "index", "block", "seat", "rep", "file", "hidden", "itdg_ms", "level_ratio_db", "q2"]].copy()
    key["lang"] = key["session_id"].map(lang)
    key["q2_reason"] = r["q2_reason"]
    key.to_csv(os.path.join(a.out, "key.csv"), index=False, encoding="utf-8-sig")
    open(os.path.join(a.out, "coding_guide.txt"), "w", encoding="utf-8").write(guide_text())
    meta = dict(created=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), seed=a.seed, version=a.version,
                since=a.since, all_listeners=bool(a.all_listeners), reasons=len(r), recode=int(n2), recode_min_days=RECODE_MIN_DAYS,
                q2_low_without_reason=missing, sample=info, codes=COLS)
    json.dump(meta, open(os.path.join(a.out, "export_info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(r)} reasons -> code.csv; {n2} -> recode.csv (code it at least {RECODE_MIN_DAYS} days after code.csv is finished, "
          f"without looking at code.csv); do not open key.csv before both are done (seed {a.seed})")
    if missing:
        print(f"warning: {missing} trials with Q2 = 1 or 2 have no reason", file=sys.stderr)


def _read_coded(path):
    d = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    miss = [c for c in ["id"] + COLS if c not in d]
    if miss:
        sys.exit(f"{path}: missing columns {miss}")
    v = d[COLS].apply(lambda col: col.str.strip())
    bad = ~v.isin(["0", "1", ""])
    if bad.any().any():
        rows = d.loc[bad.any(axis=1), "id"].tolist()
        sys.exit(f"{path}: values other than 0, 1 or blank in rows {rows[:10]}")
    blank_rows = d.loc[(v == "").all(axis=1), "id"].tolist()       # not coded at all
    part = d.loc[((v == "").any(axis=1)) & ~((v == "").all(axis=1)), "id"].tolist()
    if part:
        print(f"note: {path}: {len(part)} rows partly blank; blanks count as 0 ({part[:10]})", file=sys.stderr)
    out = v.replace("", "0").astype(int)
    out.insert(0, "id", d["id"].str.strip())
    return out[~out["id"].isin(blank_rows)].set_index("id"), blank_rows


def cohen_kappa(x, y):
    """Cohen's kappa for two binary ratings; NaN when chance agreement is 1 (both codings used one value only)."""
    x, y = np.asarray(x), np.asarray(y)
    po = float(np.mean(x == y))
    p1, p2 = x.mean(), y.mean()
    pe = p1 * p2 + (1 - p1) * (1 - p2)
    return po, (np.nan if pe >= 1 else (po - pe) / (1 - pe))


def _check_interval(a):
    """Warning only: was the recoding finished at least RECODE_MIN_DAYS after the first coding (file times; export time)?
    File times change when files are copied, so this is a reminder, not a check that can be relied on."""
    day = 86400
    t_first = (datetime.datetime.fromisoformat(a.first_done).timestamp() if a.first_done else os.path.getmtime(a.first))
    t_re = os.path.getmtime(a.recode)
    src = "--first-done" if a.first_done else "file time of " + os.path.basename(a.first)
    info = a.info or os.path.join(os.path.dirname(os.path.abspath(a.first)), "export_info.json")
    if os.path.exists(info):
        created = datetime.datetime.fromisoformat(json.load(open(info, encoding="utf-8"))["created"]).timestamp()
        if t_re - created < RECODE_MIN_DAYS * day:
            print(f"warning: recoding saved {(t_re - created) / day:.1f} days after the export ({info}); the rule is at least "
                  f"{RECODE_MIN_DAYS} days after the first coding is finished", file=sys.stderr)
    else:
        print(f"note: {info} not found; export time not checked", file=sys.stderr)
    gap = (t_re - t_first) / day
    if gap < RECODE_MIN_DAYS:
        print(f"warning: recoding saved {gap:.1f} days after the first coding ({src}); the rule is at least {RECODE_MIN_DAYS} days. "
              "File times change when files are copied: give --first-done YYYY-MM-DD if this is wrong", file=sys.stderr)


def agree(a):
    _check_interval(a)
    c1, b1 = _read_coded(a.first)
    c2, b2 = _read_coded(a.recode)
    ids = sorted(set(c1.index) & set(c2.index))
    if not ids:
        sys.exit("no id in both codings")
    rows, dis = [], []
    for c in COLS:
        x, y = c1.loc[ids, c].values, c2.loc[ids, c].values
        po, k = cohen_kappa(x, y)
        rows.append(dict(code=c, attribute=NAME[c], n=len(ids), both_1=int(((x == 1) & (y == 1)).sum()), both_0=int(((x == 0) & (y == 0)).sum()),
                         only_first=int(((x == 1) & (y == 0)).sum()), only_recode=int(((x == 0) & (y == 1)).sum()),
                         percent_agreement=round(100 * po, 1), kappa=(round(k, 3) if not np.isnan(k) else np.nan),
                         interpret=bool(not np.isnan(k) and k >= KAPPA_MIN)))
        for i, xi, yi in zip(ids, x, y):
            if xi != yi:
                dis.append(dict(id=i, code=c, first=int(xi), recode=int(yi)))
    ag = pd.DataFrame(rows)
    os.makedirs(a.out, exist_ok=True)
    ag.to_csv(os.path.join(a.out, "agreement.csv"), index=False)
    pd.DataFrame(dis, columns=["id", "code", "first", "recode"]).to_csv(os.path.join(a.out, "disagreements.csv"), index=False)
    print(f"{len(ids)} reasons in both codings (not coded: first {len(b1)}, recode {len(b2)}; "
          f"only in the recoding: {len(set(c2.index) - set(c1.index))})")
    print(ag[["code", "n", "both_1", "only_first", "only_recode", "percent_agreement", "kappa", "interpret"]].to_string(index=False))
    print(f"intra-coder agreement. kappa < {KAPPA_MIN} or undefined (only one value used in both codings): frequencies only, "
          f"not interpreted by condition. Differences: {len(dis)} -> disagreements.csv (reported, not corrected)")


def tally(a):
    c1, blank = _read_coded(a.first)
    key = pd.read_csv(a.key, encoding="utf-8-sig")
    if blank:
        sys.exit(f"{a.first}: {len(blank)} rows not coded ({blank[:10]}); every reason is coded in the first coding")
    d = key.merge(c1.reset_index(), on="id", how="inner")
    if len(d) != len(key):
        sys.exit(f"ids do not match: key {len(key)}, coded {len(c1)}, matched {len(d)}")
    flag = {}
    if a.agreement:
        ag = pd.read_csv(a.agreement)
        flag = {r.code: not bool(r.interpret) for r in ag.itertuples()}
    head = {c: NAME[c] + (" †" if flag.get(c) else "") for c in COLS}
    d["condition"] = np.where(d["hidden"] == 1, "hidden reference", "")
    os.makedirs(a.out, exist_ok=True)
    md = ["# Q2 reasons: code frequencies per condition", "",
          f"First coding (final). Counts are reasons (trials with Q2 = 1 or 2); one reason can have several codes. No tests.",
          ("† = intra-coder Cohen's kappa < 0.60 or undefined in the recoded subset: frequencies only, not interpreted by condition." if a.agreement
           else "No agreement file given: intra-coder kappa not yet checked."), ""]
    for mode, g in d.groupby("mode"):
        cond = g[g["hidden"] == 0].groupby(["seat", "itdg_ms", "level_ratio_db"])
        tab = cond[COLS].sum()
        tab.insert(0, "n_reasons", cond.size())
        hid = g[g["hidden"] == 1]
        if len(hid):
            hrow = hid.groupby("seat")[COLS].sum()
            hrow.insert(0, "n_reasons", hid.groupby("seat").size())
            hrow.index = pd.MultiIndex.from_tuples([(s_, "ref", "ref") for s_ in hrow.index], names=tab.index.names)
            tab = pd.concat([tab, hrow])
        total = tab.sum().to_frame().T
        total.index = pd.MultiIndex.from_tuples([("all", "", "")], names=tab.index.names)
        tab = pd.concat([tab, total]).astype(int)
        tab.rename(columns=head).to_csv(os.path.join(a.out, f"tally_{mode}.csv"))
        md += [f"## {mode}", "", "| seat | ITDG (ms) | level (dB) | n | " + " | ".join(head[c] for c in COLS) + " |",
               "|" + "---|" * (4 + len(COLS))]
        for idx, row in tab.iterrows():
            it, lv = idx[1], idx[2]
            it = "" if it == "" else (it if isinstance(it, str) else f"{it:g}")
            lv = "" if lv == "" else (lv if isinstance(lv, str) else f"{lv:+g}")
            md.append(f"| {idx[0]} | {it} | {lv} | {row['n_reasons']} | " + " | ".join(str(row[c]) for c in COLS) + " |")
        md.append("")
    md.append("ref = hidden reference (path A alone, same as the seat's reference sound).")
    open(os.path.join(a.out, "tally.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(d)} reasons -> tally_<mode>.csv, tally.md" + (f"; flagged codes: {[c for c in COLS if flag.get(c)]}" if a.agreement else ""))


def main():
    ap = argparse.ArgumentParser(description="Q2 reason coding: export, agree, tally")
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("export", help="neutral ids in random order: coding sheets (code, recode) and key")
    g = e.add_mutually_exclusive_group(required=True)
    g.add_argument("--sheet", nargs=2, metavar=("TRIALS_CSV", "SESSIONS_CSV"))
    g.add_argument("--json", nargs="+")
    e.add_argument("--version", default="pilot2-1.3", help="site version ('' = all); same default as run_analysis.py")
    e.add_argument("--since", default="", metavar="YYYY-MM-DD", help="first day of data collection, as for run_analysis.py")
    e.add_argument("--seed", type=int, required=True, help="random seed for the order, the ids and the recoding subset")
    e.add_argument("--all-listeners", action="store_true", help="also excluded listeners (default: main analysis sample)")
    e.add_argument("--out", default="q2_coding")
    a2 = sp.add_parser("agree", help="intra-coder kappa and agreement per code (first coding vs recoding)")
    a2.add_argument("first", help="first coding (code.csv, filled in)"); a2.add_argument("recode", help="recoding (recode.csv, filled in)")
    a2.add_argument("--info", default="", help="export_info.json (default: next to the first coding)")
    a2.add_argument("--first-done", default="", metavar="YYYY-MM-DD", help="day the first coding was finished (default: its file time)")
    a2.add_argument("--out", default="q2_coding")
    t = sp.add_parser("tally", help="code counts per seat x ITDG x level ratio")
    t.add_argument("first", help="first coding (final codes)"); t.add_argument("key"); t.add_argument("--agreement", default=""); t.add_argument("--out", default="q2_coding")
    a = ap.parse_args()
    {"export": export, "agree": agree, "tally": tally}[a.cmd](a)


if __name__ == "__main__":
    main()
