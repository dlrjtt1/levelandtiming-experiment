# Analysis (pilot 2)

One command from the raw results to the report, with the decisions fixed before data collection.

## Run on real data

1. In the Google Sheet, download the tabs **trials** and **sessions** as CSV (File > Download > CSV, one tab at a time).
2. Put them in a folder that is **not** inside this repository (participant data must not be pushed).
3. Run:

```sh
pip install pandas scipy statsmodels matplotlib
python analysis/run_analysis.py --sheet path/to/trials.csv path/to/sessions.csv --out path/to/out --since 2026-12-14
```

`--since` is the first day of data collection for the main experiment (2026-12-14; moved from 2026-12-07 on 2026-12-04). Earlier sessions — function checks of the
site and procedure — are dropped. Participant codes are assigned at random and cannot be typed (2026-11-29), so test runs can no
longer be marked with a `TEST` code: give this date whenever real data are analysed.

Result files sent by e-mail (when a participant's transmission failed) can be read instead with
`--json path/to/levelandtiming_*.json`. Both inputs give the same numbers.

Output per mode (lab = main data, online = secondary, analysed separately):

| file | what |
|---|---|
| `report_lab.md` | the report: exclusions, planned contrasts, sensitivity analysis, mixed model, data quality, limits |
| `fig_contrasts_lab.png/.svg` | planned contrasts with CIs |
| `fig_means_lab.png/.svg` | mean answers by seat × level ratio × ITDG |
| `contrasts_lab_main.csv`, `contrasts_lab_all.csv` | contrasts after / before exclusions |
| `lmm_lrt_lab_main.csv`, `lmm_lrt_lab_all.csv` | mixed-model likelihood-ratio tests |
| `clmm_lrt_lab_main.csv`, `clmm_lrt_lab_all.csv` | the same tests in a cumulative link mixed model (ordinal answers) |
| `valid_conditions_lab_main.csv` | per condition: Q1–Q3 means and lower 95 % CI bounds, and whether all three are above 3 |
| `screening_lab.csv`, `screening_online.csv` | criteria A–E per participant (incl. `screen`, `screen_short_side`, `exclude_E`) |
| `q2_reasons_lab.csv`, `q2_reasons_online.csv` | every written reason for Q2 = 1 or 2 (column `q2_reason`, site v0.4), all listeners, as written; for the later classification (comb filter coloration, post-echoes, …); not used in any test |

### Q2 reasons: coding (`q2_reasons.py`, rule fixed for the OSF pre-registration; one coder since 2026-12-04)

Reasons written for Q2 = 1 or 2 are coded with the fixed list in `q2_codes.py` (SAQI attributes with their circumscriptions,
Lindau et al. 2014, doi:10.3813/AAA.918778, plus Other and Not codable; several codes per reason allowed). Sessions are those of
the main analysis (same `load.py`, `clean()` and exclusions A–E; `--all-listeners` adds the excluded listeners). One coder, the
experimenter, codes everything blind to condition; at least two weeks after finishing, a random 20 % is coded again without
looking at the first coding, and the intra-coder agreement is reported. The first coding is final; differences are not corrected.
The coder reads Korean, Japanese and English, so the reasons are coded as written.

```sh
python analysis/q2_reasons.py export --sheet trials.csv sessions.csv --since 2026-12-14 --seed 20261214 --out q2c
#  code.csv    all reasons, random order, neutral ids R001…: id, reason, one column per code (fill 0/1) -> first coding
#  recode.csv  random 20 % (at least 30; all if fewer than 30), own order, same format -> recoding, >= 14 days later
#  coding_guide.txt  code list and definitions
#  key.csv     id -> session, trial, seat, ITDG, level ratio, score, language: do not open before both codings are done
#  export_info.json  seed, settings, counts, export time (the same seed gives the same files)
python analysis/q2_reasons.py agree q2c/code_done.csv q2c/recode_done.csv --out q2c   # [--first-done YYYY-MM-DD]
#  agreement.csv: per code n, both 1, only first, only recode, percent agreement, Cohen's kappa (present/absent),
#  interpret (kappa >= 0.60; undefined kappa = not interpreted); disagreements.csv: id, code, both values.
#  Warns (does not stop) if the recoding file is saved less than 14 days after the first coding (its file time, or
#  --first-done) or after the export time in export_info.json. File times change when files are copied.
python analysis/q2_reasons.py tally q2c/code_done.csv q2c/key.csv --agreement q2c/agreement.csv --out q2c
#  tally_<mode>.csv, tally.md: counts of each code per seat x ITDG x level ratio (hidden references apart); † = kappa < 0.60
```
Counts only, no tests. Coding sheets must hold 0, 1 or blank; blanks in a partly coded row count as 0, a row with no code at all
is left out of `agree` and stops `tally`.
| `sessions_all.csv` | every session received, with the reason it was dropped (debug, test code, incomplete, repeat) |

## What it does (fixed in advance)

- **Cleaning:** drops debug runs, participant codes containing `TEST`, other site versions, unfinished sessions,
  and a second session of the same participant code; removes re-sent duplicate trials.
- **Exclusion:** criteria A (hidden reference, Q2 ≤ 2 in 2 of 4), B (centre-seat retest mean |difference| ≥ 1.6), same rule as
  `tools/screening.py`, and C (eligibility: "yes" to the post-question on hearing problems; "don't know" is kept; decided
  2026-11-28 before any data), D (repeat participation: "yes" to the post-question on taking part before; decided
  2026-11-29) and E (online device: online sessions whose recorded `screen` ("WxH", CSS px) has a shorter side < 600 px,
  i.e. a phone held upright or sideways; online is taken on computers only; lab sessions are not checked; an empty or
  unreadable value is not excluded and only counted in the report; decided 2026-12-01 before any data). Every analysis is
  reported with and without the excluded listeners.
- **Primary tests:** each listener's contrast of mean answers, one-sample t over listeners (as in `tools/power_sim.py`),
  effect in answer points with 95 % CI and d_z.
  - H1: mean(−6, −3 dB) vs +6 dB, Holm over Q1–Q3
  - level steps −6/−3, −3/0, 0/+6: Bonferroni × 4; −9 vs −6: equivalence (TOST, ±0.3 points, 90 % CI)
  - ITDG 0/20, 0/40, 20/40 ms: Holm within each item
  - H2: ITDG × seat = (20 − 0 ms at the side seats) − (20 − 0 ms at the centre); secondary: side seats, 20 ms vs mean(0, 40)
  - ITDG × level: exploratory
- **Supporting model:** linear mixed model, answer ~ level × ITDG × seat (sum coding) + random intercept per listener,
  likelihood-ratio test per term. The answers are 5-point ordinal, so this is an approximation; the contrasts are primary.
- **Sensitivity analysis (ordinal model):** the same terms in a cumulative link mixed model (logit link, random intercept per
  listener, `analysis/clmm.py`), with a likelihood-ratio test per term. The report marks every term whose verdict at .05
  differs from the linear mixed model. `clmm.py` was checked against R `ordinal::clmm` on simulated data: log-likelihood
  within 0.002, same listener SD and likelihood ratios (`python analysis/check_clmm.py trials.csv sessions.csv q1`, needs R
  with the `ordinal` package; not needed for the analysis itself).
- **Conditions where all three ratings stay above the midpoint (exploratory, rule fixed 2026-11-28 before data):** for each
  seat × ITDG × level ratio, the lower bound of the 95 % CI of the mean over listeners is above 3 for Q1, Q2 and Q3 (centre
  seat: each listener's mean of the two repetitions). No multiplicity correction; a description, not a test.
- **Q1–Q3 merge rule (fixed 2026-11-30 before data; replaces the earlier fixed threshold ρ ≥ 0.8, which had no source):**
  per listener, `r13` = Spearman correlation of Q1 and Q3 over the 60 trials without hidden references; `r_retest_q1`,
  `r_retest_q3` = Spearman correlation between the two centre-seat repetitions (15 conditions, paired by file);
  at group level, `m13` = median of `r13`; `g_q1`, `g_q3` = medians of `r_retest_q1`, `r_retest_q3`;
  `r_ref` = √(`g_q1` · `g_q3`), the geometric mean, because an observed correlation is attenuated by the reliabilities of
  both measures (Spearman, C. 1904. The proof and measurement of association between two things. *The American Journal
  of Psychology* 15(1), 72–101, doi:10.2307/1412159). Only an undefined value (one answer value only) leaves a median;
  **no listener is dropped** for a retest correlation ≤ 0: with 15 conditions these correlations are noisy and often
  ≤ 0, and dropping them (the second version of the rule) pushed the reference upwards. The first version used the
  smaller of the two, which let one unreliable item push the decision towards "merge". Decision: `g_q1` or `g_q3` ≤ 0
  → "separate" (no reproducible condition effect on that item); else `m13` ≥ `r_ref` → "merge" (ties merge, the rule
  has no margin, so the decision can flip with the sample when the two values are close): the main tests (H1, level
  steps, −9/−6 equivalence, ITDG pairs, H2) are run once more on `q13 = (q1 + q3) / 2` and reported as an extra item;
  the Q1 and Q3 results stay. Otherwise "separate", no extra analysis; "undetermined" only if no listener has a
  defined `r13`. Before and after
  exclusions, as everything else. Outputs: `merge_rule_*.csv` (per listener), `merge_decision_*.csv`,
  `contrasts_q13_*.csv` (only when merged).
- **Exploratory: shape of the condition effects on Q1 vs Q3:** per listener, (contrast on Q1) − (contrast on Q3) for the
  three ITDG pairs and H2; mean and 95 % CI, no test, no correction (`profile_q1_minus_q3_*.csv`).
- **Data quality:** hidden-reference answers, `q1_hard` rate, centre-seat retest, descriptive correlations of Q2 with
  Q1/Q3, duration, listening time, comprehension-quiz attempts, post-questionnaire, Mac volume (lab).

## Test with simulated data

```sh
python analysis/simulate.py --out /tmp/sim
# checks of the Q1-Q3 merge rule: --q3 same (expect "merge"), --q3 independent (expect "separate"),
# --q3 noise (Q3 pure noise: expect "separate" or "undetermined", never "merge");
# --constant 2 adds two listeners who answer 3 everywhere (their correlations are undefined and leave the medians)
python analysis/simulate.py --out /tmp/sim_same --q3 same --constant 2
python analysis/run_analysis.py --sheet /tmp/sim/trials.csv /tmp/sim/sessions.csv --out /tmp/sim_out
```

`simulate.py` makes **simulated** answers from assumed effects (the pilot-1 sizes used in the power analysis) and plants
a debug session, a test code, an unfinished session, re-sent duplicates and two random responders. The report then starts
with a banner saying the data are simulated. These numbers are not perceptual results.
