# levelandtiming-experiment

Listening-experiment page for the second pilot (BRAS CR3 hall model, AuralPaths stimuli): effects of the time and level
differences between the direct sound and the PA-reinforced sound on localisation, timbre and image stability, at three seats.

Status (2026-12-11): the page (`web/`, version pilot2-1.4: as pilot2-1.1 — questions v0.4, rules screen, larger PA cabinets in the seat pictures — plus background loading of the next seat block's sounds (1.2) and score labels (5 / 1) in the table at the end of the rating instructions (1.3) and a "Back" button on the screens before the practice (1.4)) works from start to end in online and lab mode; it is served at
https://dlrjtt1.github.io/levelandtiming-experiment/ (GitHub Pages) and the receiver (Google Apps Script, `gas/`, set-up in
`gas/README.md`) is deployed and answers. Automated checks: smoke test and two lab stress tests (`tools/`). Seat pictures from
Unreal Engine (MetaHuman performers, 3840×2160) are in `web/img/`. No ethics review is filed (decided 2026-11-30 with the supervisor:
none of the 16 checklist items applies); runs before the first day of data collection are function checks only. The stimulus audio is in `web/audio/` (online set and HD600 lab set, FLAC; hosted with permission from
Prof. Tapio Lokki, Aalto University, e-mail of 2026-11-27). Not in the repository: the source recordings (`mozart_mp3/`). To do before data collection:
native check of the Japanese texts. Not made: local Rust
server for the lab runs (`server/`, no longer needed: lab mode uses the same static page and receiver).

Local preview: put the FLAC files in `web/audio/online/{main,practice}/`, then double-click `start_preview.command` (macOS; serves
`web/` at http://localhost:8000/?mode=online). Add `&debug=1` for a short run with two trials per block (it does not use up a seat
order from the balanced assignment).

Face-to-face runs (lab mode): put the HD600 set (FLAC 24 bit copies of `pilot2s_lab_HD600` and `pilot2s_practice_lab_HD600`) in
`web/audio/lab/{main,practice}/` and double-click `start_lab.command` (http://localhost:8000/?mode=lab). Lab mode skips the
headphone and volume screens (the experimenter fixes headphones and level) and sends to the same receiver as the online runs; the
sheet keeps the two apart in the column `mode`, and seat orders are balanced separately for each mode.

## Layout
- `web/` static page. `config.js` settings, `design.js` presentation order, `app.js` screens/playback/recording,
  `i18n/{ko,ja,en}.json` texts, `design.json` condition list.
- `tools/make_design.py` builds `web/design.json` from the stimulus set's `stimuli.csv`, `manifest.json` and `practice.csv`.
- `tools/make_i18n.py` writes the three text files (edit the texts there).
- "Back" (pilot2-1.4): the screens from the headphone check (online) or the left–right check (lab) to the practice intro have a
  quiet "Back" button left of "Next" that goes to the screen just before (never to the consent; nothing after the practice has
  started). A screen entered again is done afresh: its stored values (rules time, headphone model, left–right errors, volume
  setting and listening time, quiz attempts and wrong answers) are cleared on entry and set again when it is left, so the last
  pass is what is stored. `back_count` in the session counts the steps back.
- Sound loading (pilot2-1.2): while the participant is busy, the page fetches the next seat block's sound files in the background
  (the first seat from the practice on, the next seat right after a seat block has started; three at a time), keeps them as raw
  bytes and decodes them only when that block starts. A failed background fetch is dropped silently; the block start still shows
  the progress bar (with retry) for whatever is missing. Sound files, design, questions and screen texts are as in pilot2-1.1.
- Seat and trial screens are see-through panels over a full-window picture of the hall seen from the listener's seat
  (`web/img/seat_{L,C,R}.jpg`, ear position and head direction as in the BRIRs, 94° horizontal view). See "Seat pictures".
- `tools/test_design.js` checks of the order logic (`node tools/test_design.js`).
- `tools/smoke_test.py` full run, online and lab mode (`python tools/smoke_test.py`). The receiver is answered by the test in
  both modes, so no test session reaches the real sheet.
- `tools/stress_lab.py`, `tools/stress_lab2.py` stress tests of the page: odd participant behaviour (double clicks, reloads, two tabs, random input for a whole session), a receiver that is down, slow, silent or answers `ok:false`, a page server that dies mid-block, blocked storage, damaged saved sessions, small windows. Nothing reaches the real sheet. `stress_lab2.py` runs the lab mode by default and the online mode with `MODE=online python tools/stress_lab2.py` (headphone screen, code W…, no Mac volume check).
- `tools/back_test.py` the "Back" button (pilot2-1.4), online and lab: random steps back on the screens before the practice (also
  while a sound plays), a reload in the middle, then the whole session; checks where "Back" appears, that a screen is done afresh
  and the last pass is stored, `back_count`, that no sound keeps playing, and that all trials are sent (`python tools/back_test.py [runs]`).
- These tools use Google Chrome if it is installed, otherwise Playwright's own Chromium (`python -m playwright install chromium` once, e.g. on a Mac with only Brave). They follow the pilot2-1.1 screens: rules screen after consent, and a reason typed whenever Q2 is 1 or 2.
- `tools/results_to_csv.py` downloaded result files -> `sessions.csv`, `trials.csv`.

## Audio
`<audioBase>/main/<file>.<ext>` (45 conditions + 3 references) and `<audioBase>/practice/<file>.<ext>` (4 practice + 1 volume file).
Online: `web/audio/online/…flac` (set without headphone EQ). Lab: `web/audio/lab/…flac` (HD600 set, 24 bit). Checksums: `web/audio/MD5SUMS.txt`.
For a local try-out: put or link the WAV folders as `web/audio_test/main` and `web/audio_test/practice`, run
`python -m http.server --directory web 8000`, open `http://localhost:8000/?debug=1&audiobase=audio_test&ext=wav`.

## URL options
`mode=online|lab`, `lang=ko|ja|en`, `debug=1` (2 trials per repetition, 1 s minimum listening), `order=LCR…` (fix the seat order),
`pid=…`, `audiobase=…`, `ext=wav|flac`.

## Design
3 seats (blocked; order one of 6) x 15 conditions (ITDG 0/20/40 ms x level ratio -9/-6/-3/0/+6 dB) ; centre seat twice, side seats once (config.js `repetitions`) = 60 trials, plus one hidden reference (path A only, file `<seat>_s00`) per repetition = 64 trials. A comprehension check (3 items, no sound) follows the instructions. Screening rules: `python tools/screening.py results/*.json`. Screenshots of a full Korean session: `python tools/tour.py <outdir>`. Stimuli 12.1 s (set pilot2s_*), target session under 30 min.
Reference (direct sound only) once at the start of each seat. Rating possible after 5 s of listening; replays allowed and counted.

## Seat pictures (`render/`)
Rendered offline with Blender (Cycles, `pip install bpy`), because the camera never moves.
- Hall: the BRAS CR3 model with the BRAS 360° photo (`CR3 medium room/Pictures/CR3_360panorama.jpg`) projected onto it from
  where it was taken. That point was found with `tools/fit_pano.py` (model edges matched to the photo's edges): x 7.7 m, centre
  line, 1.7 m high, i.e. 0.5 m above and 0.14 m in front of seat C's ear. The photo surfaces also light the added objects; the stage
  floor is partly diffuse so performers cast shadows on it. From L and R (4 m to the side) near objects in the photo are slightly displaced.
- Added: ground-floor audience chairs (after the BRAS seating photographs: ivory frame, blue-green velvet, seats folded), parquet,
  the two PA loudspeakers on stands (assumed; CR3 has none), the singer (standing, floor-length gown) and ten seated players
  (contrabass standing) with chairs, music stands and simple modelled instruments, at the source positions of the stimuli.
  People: Microsoft Rocketbox avatars (MIT), posed with the Rocketbox sitting/standing poses and two-bone arm IK.
- Steps: `tools/make_scene.py <config>` (writes `render/cr3.obj`, `render/scene.json`), copy the BRAS photo to
  `render/CR3_360panorama.jpg`, `render/get_assets.sh`, `python render/scene.py render/cr3_seats.blend`,
  `python render/render_seats.py render/cr3_seats.blend render/out 128 2560`, convert to JPEG in `web/img/`.
  `render/preview.py` renders any other view for checking.
- Unreal Engine route (chosen 2026-11-24 for realistic people, MetaHuman): `python render/bake_hall.py` bakes the projected photo
  into 8 hall textures (4096 px, about 150 px/m where the listeners look) and exports the hall, stage floor and parquet as FBX;
  `python render/export_ue.py` exports chairs, PA, stage props, instruments, seat cameras, performer markers and `layout_ue.csv`;
  `render/check_ue_export.py` re-imports everything and renders `ref_seat_*.png`. Work steps in UE: `render/ue/README_UE.md`. 2560 x 1440, 128 samples: about 15-20 min per seat on 2 CPU cores.
- PA loudspeakers (2026-12-04, supervisor's comment: too small and dark to notice): cabinets drawn 1.5 times the assumed size
  (0.45 × 0.45 × 0.72 m instead of 0.30 × 0.30 × 0.48 m); cabinet centre (`scene.json` `pa`), stands and colour unchanged, stimuli unchanged.
  `Blender -b --python render/export_pa_ue.py -- 1.5` writes `ue/CR3_PA_v2.fbx` (not in the repository), `render/ue/scripts/cr3_reimport_pa.py`
  swaps the mesh in UE; the three seat pictures were then taken again with the same settings (quality 4, 3840 × 2160, 94°).

## Sources and licences of the material
Hall model, hall photograph and loudspeaker directivity: BRAS (Aspöck et al. 2020, doi:10.14279/depositonce-6726.3, CC BY-SA 4.0;
check the licence of the photographs and credit them on the page before the online version is public).
People in the seat pictures: MetaHuman (Epic Games; pictures rendered in Unreal Engine 5.8). Lower side walls (wainscot), extra seats, instruments and clothing are reconstructions (`render/side_fix.py`, `render/instruments_v3.py`, UE scripts in the experimenter's `UE_CR3_pilot2/` folder).
Avatars and poses of the earlier Blender pictures: Microsoft Rocketbox (Gonzalez-Franco et al. 2020, doi:10.3389/frvir.2020.561558, MIT licence).
Music: Aalto anechoic recordings (Pätynen, Pulkki & Lokki 2008, doi:10.3813/AAA.918104), free for academic research.
The stimuli in `web/audio/` are derived from these recordings and are published here for this listening test with the permission of
Prof. Tapio Lokki (2026-11-27). They are not covered by the licence of the code; ask Aalto before reusing them elsewhere.
