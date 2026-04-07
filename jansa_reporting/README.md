# JANSA Reporting Tool

Batch reporting tool for project **P17&CO Tranche 2**. Reads a ZIP file produced by the GrandFichier Updater pipeline and generates 14 standalone HTML performance fiches — one per consultant — plus an index page and an interactive viewer.

---

## Overview

Each weekly run takes roughly 30 seconds and produces a self-contained output folder:

```
REPORTING_S14_2026/
├── viewer.html                              ← interactive dashboard (open this first)
├── INDEX_REPORTING_S14_2026.html            ← summary index of all 14 consultants
├── FICHE_BUREAU_DE_CONTROLE_SOCOTEC_S14_2026.html
├── FICHE_ARCHI_MOX_S14_2026.html
├── FICHE_AMO_HQE_LE_SOMMER_S14_2026.html
└── ... (14 fiches total)
```

Open `viewer.html` in a browser. It shows a landing page with a card for each consultant (key stats at a glance), lets you click into any fiche, and has a one-click **Print / PDF (A3)** button that renders all 14 fiches back-to-back.

---

## Requirements

- Python 3.11+
- `openpyxl` ≥ 3.1
- `jinja2` ≥ 3.1

Install:

```bash
pip install openpyxl jinja2
```

---

## Usage

```bash
python main.py <zip_path> [output_dir]
```

`zip_path` — the ZIP file produced by the GrandFichier Updater pipeline (contains the GED dump Excel and `updated_grandfichier.xlsx`).

`output_dir` — optional. Defaults to `REPORTING_S<WW>_<YYYY>/` next to the ZIP.

**Example:**

```bash
python main.py run_20260406_125055.zip
# → writes to ./REPORTING_S14_2026/
```

**Expected console output:**

```
============================================================
  JANSA Reporting Tool
  Input: run_20260406_125055.zip

[1/5] Extracting ZIP...
[2/5] Extracting DATA_DATE...
  DATA_DATE = 31/03/2026 (S14 2026)
[3/5] Reading GED dump...
  [ged] Read 18,822 rows from 'Vue détaillée des documents 1'
[4/5] Reading GrandFichier...
  [gf] RAPPORT_SOCOTEC: 344 records
  [gf] 35 LOT sheets found
[5/5] Generating fiches...
  → BUREAU DE CONTRÔLE — SOCOTEC... 2,612 rows  merged=104 ✓
  → ARCHI MOX... 1,983 rows ✓
  ...
  Done. 14 fiches generated.
============================================================
```

---

## Validation numbers (S14 2026)

After a run, verify these key figures:

| Consultant | Metric | Expected |
|---|---|---|
| ARCHI MOX | total | 1 983 |
| ARCHI MOX | VSO | 294 |
| ARCHI MOX | VAO | 841 |
| ARCHI MOX | REF | 181 |
| ARCHI MOX | HM | 407 |
| ARCHI MOX | open | 260 (94 ok / 166 retard) |
| BUREAU DE CONTRÔLE — SOCOTEC | total after merge | 2 612 |
| BUREAU DE CONTRÔLE — SOCOTEC | merged (non saisi GED) | 104 |
| BUREAU DE CONTRÔLE — SOCOTEC | non_saisi % | 4.0% |
| BUREAU DE CONTRÔLE — SOCOTEC | open | 1 911 (120 ok / 1 791 retard) |

---

## Project structure

```
jansa_reporting/
├── main.py                    Entry point — orchestrates the full pipeline
├── config.py                  All constants: 14 consultants, 96 LOT→GF codes, colours
├── ged_reader.py              Opens ZIP, reads DATA_DATE, parses 18K-row GED dump
├── gf_reader.py               Reads GrandFichier: LOT sheets + RAPPORT_* dicts
├── rapport_merger.py          Merge logic for 4 BET consultants (SOCOTEC, LE_SOMMER, AVLS, TERRELL)
├── normalizer.py              Status normalization, date/écart parsing, health badge logic
├── calculator.py              Computes header, Bloc 1 (monthly), Bloc 2 (cumulative), Bloc 3 (per-lot)
├── html_renderer.py           Renders Jinja2 template → HTML string for each fiche + index
├── viewer_renderer.py         Generates viewer.html with landing cards, iframe, and A3 print
├── templates/
│   └── fiche_consultant.html  Single Jinja2 template for all 14 fiches (standard + Bureau de Contrôle)
├── .gitignore
└── README.md
```

---

## Module details

### `config.py`

Defines the `ConsultantDef` dataclass and the `CONSULTANTS` list (14 entries). Also contains:

- `LOT_MAP` — 96 GED lot codes → GF sheet names (many-to-one)
- `MISSION_TO_CONSULTANT` — 54 GED mission strings → consultant slug
- `GED_COL` — column index map for the GED dump sheet
- Status label maps (`STATUS_STANDARD`, `STATUS_BUREAU_CONTROLE`, `RAPPORT_STATUS_REMAP_SOCOTEC`)
- Colour palette constants (hex values for VSO/FAV, VAO/SUS, REF/DEF, HM, En attente)

### `ged_reader.py`

- `open_zip(zip_path)` — extracts the ZIP to a temp directory and locates the two Excel files by filename pattern
- `extract_data_date(ged_path)` — reads `DATA_DATE` from the `Détails` sheet (col D, row matching "Date & heure de la demande"). **Never falls back to today's date.**
- `read_ged_rows(ged_path)` — reads all rows from sheet `Vue détaillée des documents 1` using `read_only=True, data_only=True`. Returns a list of row dicts with `status=None` and `merged=False` (filled later by the merger/normalizer).

### `gf_reader.py`

- `read_gf(gf_path)` — iterates GrandFichier sheet names. Sheets starting with `RAPPORT_` are parsed into lookup dicts keyed by NUMERO. Sheets matching LOT naming conventions are collected as `lot_sheets`. Returns `(lot_sheets, rapports)`.

### `rapport_merger.py`

- `merge_rapport(rows, rapport, is_bureau_controle, exclude_empty_numero=True)` — applies merge logic for the 4 consultants that have a RAPPORT_* sheet. Rows with an empty NUMERO are excluded (this reduces SOCOTEC raw count from 2 701 → 2 612). For each remaining EN_ATTENTE row, if the RAPPORT has an answer for that NUMERO, the status is overridden and `merged=True` is set.
- `apply_normalisation_only(rows, is_bureau_controle)` — for the 10 standard consultants that have no RAPPORT: just normalizes the `reponse` field to a status code.

### `normalizer.py`

- `normalize_status(raw, is_bureau_controle)` — maps raw GED Réponse strings to `VSO / VAO / REF / HM / EN_ATTENTE` (standard) or `FAV / SUS / DEF / HM / EN_ATTENTE` (Bureau de Contrôle).
- `normalize_rapport_status(raw, is_bureau_controle)` — maps RAPPORT `STATUT_NORM` values; remaps VSO→FAV, VAO→SUS, REF→DEF for SOCOTEC.
- `parse_date(v)` — handles both `datetime` objects (from openpyxl) and `d/m/Y` / `Y-m-d` strings.
- `health_emoji(ref_count, total_answered)` — 🟢 < 10% REF/DEF, 🟡 ≤ 20%, 🔴 > 20%.
- `non_saisi_badge(pct)` — colour-coded badge dict for the "Non saisi GED" indicator on SOCOTEC and other merge consultants.

### `calculator.py`

Produces a `computed` dict with four sections passed to the HTML template:

| Key | Description |
|---|---|
| `header` | Totals, status counts, open_ok / open_late, non_saisi %, health badge |
| `bloc1` | Non-cumulative monthly table: new docs received + new answers given per month |
| `bloc2` | Cumulative snapshot series for the stacked area chart. Invariant: `s1+s2+s3+hm+open == total` at every point |
| `bloc3` | Per-LOT breakdown rows (status counts, pill badges for open ok/late) + 4 infographic datasets |

**Key rule:** Bloc 1 is non-cumulative (each row = activity during that month only). Bloc 2 is cumulative (running totals). Never swap them.

### `html_renderer.py`

- `render_fiche(consultant, computed, template_dir)` — renders `fiche_consultant.html` with Jinja2. The `is_bc` flag controls which status labels are displayed (VSO/VAO/REF vs FAV/SUS/DEF) and which colour palette is active.
- `render_index(fiches_meta, week_num, year, template_dir)` — renders the summary index page.

### `viewer_renderer.py`

- `render_viewer(fiches_meta, week_num, year)` — generates `viewer.html` as a pure Python string (no external template file needed). Produces:
  - **Top bar** — project title, week badge, grand total docs + open count, consultant dropdown, back button, Index, Print
  - **Landing page** — responsive grid of 14 consultant cards, each with role, name, total docs, En attente count, ok/late split bar, and health emoji
  - **iframe view** — loads the selected fiche; revealed when a card or dropdown entry is chosen
  - **Print all** — fetches all 14 fiches, injects their styles and body content into a print container, triggers `window.print()`. Uses `@page { size: A3 portrait; margin: 10mm }` and `page-break-after: always` per fiche.

### `templates/fiche_consultant.html`

Single Jinja2 template handling both consultant types via the `is_bc` flag. Contains three blocs:

- **Bloc 1** — monthly activity table (non-cumulative)
- **Bloc 2** — cumulative stacked area chart (Chart.js 4.4.1, CDN, `animation: false` for print)
- **Bloc 3** — per-LOT detail table with pill badges (🟢 on-time / 🔴 late)

---

## Data flow

```
ZIP file
  └─ ged_reader.open_zip()
       ├─ ged_reader.extract_data_date()  →  DATA_DATE
       └─ ged_reader.read_ged_rows()      →  all_rows (18K+)

GrandFichier Excel
  └─ gf_reader.read_gf()
       ├─ lot_sheets  (35 LOT sheets)
       └─ rapports    {SOCOTEC: {...}, LE_SOMMER: {...}, AVLS: {...}, TERRELL: {...}}

For each of 14 consultants:
  1. Filter all_rows by consultant.missions
  2. rapport_merger.merge_rapport()     (4 consultants)
     OR normalizer.apply_normalisation_only()  (10 consultants)
  3. calculator.compute_all()           →  computed dict
  4. html_renderer.render_fiche()       →  HTML string
  5. Write FICHE_[SLUG]_S14_2026.html

viewer_renderer.render_viewer()         →  viewer.html
html_renderer.render_index()            →  INDEX_REPORTING_S14_2026.html
```

---

## Merge logic (4 consultants only)

The consultants SOCOTEC, LE_SOMMER, AVLS, and TERRELL have a `RAPPORT_*` sheet in the GrandFichier. The merge rule is:

1. Rows with an empty NUMERO are excluded entirely (incomplete GED entries).
2. For remaining rows: normalize status from the GED `Réponse` field.
3. If GED status is `EN_ATTENTE` and the RAPPORT has an entry for that NUMERO → override with the RAPPORT status and set `merged=True`.
4. GED is always the source of truth for rows that already have a status.

The count of merged rows is reported in the fiche header as the **Non saisi GED** indicator.

---

## Bureau de Contrôle (SOCOTEC)

SOCOTEC uses a different vocabulary than the other 13 consultants:

| Standard | Bureau de Contrôle |
|---|---|
| VSO (Validé sans observation) | FAV (Favorable) |
| VAO (Validé avec observation) | SUS (Suspendu) |
| REF (Refusé) | DEF (Défavorable) |

The `is_bureau_controle=True` flag on the `ConsultantDef` propagates through every module to ensure the correct labels are used in normalization, calculation, and rendering.

---

## Colour palette

| Status | Bar / line | Badge background | Badge text |
|---|---|---|---|
| VSO / FAV | `#5DCAA5` | `#E1F5EE` | `#085041` |
| VAO / SUS | `#EF9F27` | `#FAEEDA` | `#633806` |
| REF / DEF | `#F09595` | `#FCEBEB` | `#791F1F` |
| HM | `#D3D1C7` | `#F1EFE8` | `#444441` |
| En attente | `#B5D4F4` | `#E6F1FB` | `#0C447C` |
| Total line | `#185FA5` | — | — |
| Pill ok | — | `#E1F5EE` | `#085041` |
| Pill retard | — | `#FCEBEB` | `#791F1F` |

---

## Critical invariants

These rules must never be broken when modifying the tool:

1. **DATA_DATE always comes from the `Détails` sheet** — never use `datetime.today()`.
2. **openpyxl always opened with `read_only=True, data_only=True`** — the GED dump is 5+ MB / 18K+ rows; loading it in normal mode is prohibitively slow.
3. **GED is the source of truth** — RAPPORT_* sheets only supplement rows that are already `EN_ATTENTE` in the GED.
4. **Empty NUMERO rows are excluded** for the 4 merge consultants — this is intentional and explains the raw → merged row count reduction.
5. **Bloc 1 is non-cumulative, Bloc 2 is cumulative** — they must not be swapped.
6. **Bloc 2 invariant**: at every time snapshot, `s1 + s2 + s3 + hm + open == total`.
7. **LOT mapping is many-to-one**: multiple GED lot codes (e.g. A003, B003, H003, I003) all map to a single GF sheet name (e.g. LOT 03-GOE-LGD). The full mapping is in `config.LOT_MAP`.

---

## Adding or modifying a consultant

All consultant configuration lives in `config.py`. To add or change a consultant:

1. Add or edit a `ConsultantDef` entry in the `CONSULTANTS` list.
2. Update `MISSION_TO_CONSULTANT` if the consultant has new mission strings.
3. If the consultant has a RAPPORT_* sheet in the GrandFichier, set `merge_key` to the sheet suffix (e.g. `"TERRELL"`).
4. Set `is_bureau_controle=True` only if the consultant uses FAV/SUS/DEF vocabulary.

No other files need to change for a new consultant.

---

## Extending the viewer

`viewer_renderer.py` is self-contained. The `render_viewer(fiches_meta, week_num, year)` function takes the `fiches_meta` list (already built by `main.py`) and returns the complete HTML string. Edit this file to change the landing page layout, card design, or print behaviour, then re-run `main.py` to regenerate.

The `fiches_meta` list structure:

```python
[
    {
        "id":           1,
        "slug":         "BUREAU_DE_CONTROLE_SOCOTEC",
        "display_name": "BUREAU DE CONTRÔLE — SOCOTEC",
        "role":         "Bureau de Contrôle",
        "filename":     "FICHE_BUREAU_DE_CONTROLE_SOCOTEC_S14_2026.html",
        "total":        2612,
        "open_count":   1911,
        "open_late":    1791,
    },
    # ... 13 more entries
]
```
