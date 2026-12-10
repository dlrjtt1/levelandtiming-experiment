"""Code list for classifying the written reasons for Question 2 = 1 or 2 (column q2_reason, site v0.4, since pilot2-1.1).

Fixed before data collection (OSF pre-registration). One reason may get several codes.
Attribute names, categories and circumscriptions are those of the Spatial Audio Quality Inventory:
  Lindau, A., Erbes, V., Lepa, S., Maempel, H.-J., Brinkmann, F., & Weinzierl, S. (2014). A Spatial Audio Quality
  Inventory (SAQI). Acta Acustica united with Acustica, 100(5), 984-994. https://doi.org/10.3813/AAA.918778
  (open-access copy: https://doi.org/10.14279/depositonce-15275). Circumscriptions are quoted from the paper's table,
  examples left out. "Other" and "Not codable" are this study's own categories, not SAQI attributes.
Used by q2_reasons.py (export, agree, tally).
"""

# (column name in the coding sheets, SAQI attribute, SAQI category, circumscription)
CODES = [
    ("comb_filter", "Comb filter coloration", "Timbre",
     "Often perceived as tonal coloration. 'Hollow' sound."),
    ("post_echoes", "Post-echoes", "Time behaviour",
     "Copies of a sound with mostly decreasing loudness after the actually intended starting point of a sound."),
    ("ghost_source", "Ghost source", "Artifacts",
     "Spatially separated, nearly simultaneous and not necessarily identical image of a sound source."),
    ("bright_dark", "Tone color bright-dark", "Timbre",
     "Timbral impression which is determined by the ratio of high to low frequency components."),
    ("metallic", "Metallic tone color", "Timbre",
     "Coloration with pronounced narrow-band resonances, often as a result of low density of natural frequencies."),
    ("clarity", "Clarity", "General",
     "Clarity/clearness with respect to any characteristic of elements of a sound scene."),
    ("spatial_disint", "Spatial disintegration", "Geometry",
     "Sound sources, which - by experience - should have a united spatial shape, appear spatially separated."),
    ("loudness", "Loudness", "Dynamics",
     "Perceived loudness of a sound source."),
    ("other", "Other", "(this study)",
     "The reason names a perceived property not covered by the codes above."),
    ("not_codable", "Not codable", "(this study)",
     "The reason names no perceived property (e.g. empty of content, only 'unnatural', unreadable)."),
]
COLS = [c[0] for c in CODES]
NAME = {c[0]: c[1] for c in CODES}
KAPPA_MIN = 0.60          # codes with Cohen's kappa below this (or undefined) are not interpreted by condition
RECODE_FRACTION, RECODE_MIN = 0.20, 30   # recoding by the same coder: random 20 %, at least 30 reasons (all of them if fewer than 30)
RECODE_MIN_DAYS = 14                     # the recoding starts at least two weeks after the first coding is finished


def guide_text():
    """Plain-text coding guide, used for the first coding and for the recoding."""
    lines = ["Coding guide for the reasons given for Question 2 = 1 or 2 (timbre: 'did the voice sound natural compared with the",
             "reference?'). Write 1 in every code column that the reason expresses and 0 in the others; a reason may get several",
             "codes. Fill every row. Code what the listener wrote, not what you think caused it.",
             "code.csv: all reasons (first coding). recode.csv: a random subset, coded again at least two weeks after code.csv is",
             "finished, without looking at code.csv. Do not open key.csv until both are finished. Differences are not corrected.",
             "Codes (SAQI, Lindau et al. 2014, https://doi.org/10.3813/AAA.918778; circumscriptions quoted, examples left out):", ""]
    for col, name, cat, d in CODES:
        lines.append(f"{col:15s} {name} [{cat}]: {d}")
    return "\n".join(lines) + "\n"
