# cneuromod.all

Meta-repository for the [Courtois NeuroMod (CNeuroMod)](https://www.cneuromod.ca/) project — a dense fMRI database of 6 subjects scanned since 2018 across 11 experimental paradigms. Structured as a [DataLad](https://www.datalad.org/) YODA-principles dataset: each raw dataset and derivative is an independent git+git-annex repository registered here as a submodule (43 total).

## CRITICAL: do not recurse into submodules

- **Never** run `git submodule update --init --recursive` — submodules re-expose their own sub-submodules (at differing versions for provenance); recursive cloning triggers a massive, redundant filesystem
- **Never** run `datalad install -r` for the same reason
- Most data files are **git-annex symlinks** and will appear as broken symlinks until explicitly retrieved; this is expected and normal

## Essential DataLad commands

```bash
# Clone the meta-repo (metadata only, no data)
datalad clone git@github.com:courtois-neuromod/cneuromod.all.git

# Install a single submodule (git history only, no annexed data)
datalad get -n <submodule-path>

# Retrieve actual data files inside a submodule
cd <submodule-path> && datalad get <file-or-glob>

# Save submodule pointer updates
datalad save -m "description of change"
```

## Contributor naming convention

Always use **Lune Bellec** (login: `lunebellec`, profile: `https://github.com/lunebellec`) in `AUTHORS.yaml`. Never use "Pierre Bellec" or login `pbellec`.

Always use **Julie A. Boyle** (login: `julieaboyle1`, profile: `https://github.com/julieaboyle1`) — never the short form "jboyle".

## Per-dataset metadata

Each top-level dataset folder (e.g. `hcptrt/`, `anat/`) may contain metadata files that are auto-rendered into the Sphinx documentation at build time:

- **`CITATION.cff`** — Citation File Format 1.2.0 (`type: dataset`). The `preferred-citation` block points to the paper(s) users should cite. This renders as a "How to cite" tip admonition on the dataset's doc page. Citation and contributor lists are kept separate because the key reference for a dataset (often an analysis paper) may have different authors than the people who collected/curated the data.

- **`dataset_info.yaml`** — structured facts (see the schema section below). Its
  `description` supplies the dataset's blurb in the landing-page gallery, and an image at
  `docs/source/_static/datasets/<dataset>.{jpg,png}` supplies the gallery tile; without one,
  the card falls back to the dataset's emoji in `docs/source/_ext/constants.py`.

- **`contributors.json`** — per-dataset contributors using the [CRediT](https://credit.niso.org/) taxonomy. Each entry is `{"gitid" | "orcid" | "id": ..., "roles": [...]}`; the person must resolve to an entry in the root **`AUTHORS.yaml`** (name, affiliations, ORCID, GitHub ID, `verified` flag). `roles` uses the 14 official CRediT terms (e.g. `Investigation`, `Data curation`, `Software`, `Writing – review & editing`). Funders go in a separate `funding: [{"name": ...}]` list, not in `contributors`. Renders as a "Contributors" admonition grouped by CRediT role, with names linked to ORCID, then GitHub, then `profile`. Schemas: `docs/contributors.schema.json` and `docs/authors.schema.json`; unresolved IDs or invalid roles raise Sphinx warnings.

The Sphinx pipeline in `docs/source/conf.py` discovers these files automatically — no manual wiring needed. Add a `README.md` to a dataset folder and it appears in the docs; add `CITATION.cff` and/or `contributors.json` alongside it and the citation/contributor blocks render automatically.

### `dataset_info.yaml` schema

Defined in `docs/schema.json`; auto-rendered labels/emoji are in `docs/source/_ext/constants.py`. Key rules:

**`description` (top level)** — a one-line plain-text summary of the dataset, used as the
blurb on the landing-page dataset gallery. Keep it to a single sentence and do **not** put
subject counts or hours in it: those are machine-generated into `stats` and would drift.
It falls back to the first `tasks[].label` when absent. `docs/schema.json` describes the
`stats` object only, so this key needs no schema change.

**`stats` section** — all numeric data goes here and is auto-rendered. Valid keys:
- `subjects_n` (integer)
- `neuroimaging`: `fmri`, `eeg`, `meg`, `ieeg`, `calcium_imaging` — each a `{total_h, per_subject_h}` object
- `tasks`: `game`, `video`, `audio`, `speech_listening`, `text_reading`, `resting_state`, `controlled`, `contrasts`, `images`
  - `game` (not `gameplay`) — use `{total_h, per_subject_h}`
  - stimulus types (`video`, `audio`, `speech_listening`, `text_reading`, `images`) — use `{total_unique, per_subject_unique, total_with_repetition, per_subject_with_repetition}`
- Any `tasks.*` block may carry `source: $FMRI` (optionally with `source_fields: [...]` to limit which fields): CI then writes the fMRI `total_h`/`per_subject_h` into the block's `total_*`/`per_subject_*` fields (all of them when `source_fields` is absent). The marker stays in the yaml.
- `physiology`: `ecg`, `respiration`, `plethysmograph`, `eda`, `eye_tracking` — each a `{total_h, per_subject_h}` object. **All physiology in `stats` is auto-rendered; do not duplicate it in `modalities`.**

**`modalities` section** — manual list for things not captured in `stats` (e.g. game log file types, eyetracking availability when `eye_tracking` is absent from stats). Do not list physiology signals here.

**`subjects` section** — list of `{id, status}` objects; valid statuses: `available`, `partial`, `pending`, `not_collected`, `collected_not_released`.

**`maturity` section** — hand-maintained trust level, rendered as a badge in the gallery and a
**Maturity** row on the dataset page. Shape: `{level, validation: [bibkeys], reuse: [bibkeys], note}`.
Bibkeys must exist in `docs/source/cneuromod_references.bib` (unknown keys raise a Sphinx warning,
as does an unknown level). Levels:
- `reference` — formal validation paper **and** substantial reuse
- `stable` — formal validation paper **or** substantial reuse
- `beta` — complete (all planned participants released, fMRIPrep derivatives, docs README) but neither validated nor substantially reused
- `alpha` — anything short of `beta`

*Validation* = a dedicated paper testing that the dataset carries its intended signal (general
QC metrics alone do not count). *Substantial reuse* = at least 3 papers using the data to answer
a research question, excluding the dataset's own validation paper. Not named `status`, which
already means availability in `subjects[]`/`modalities[]`.

### Machine-generated fields — do not hand-edit

`stats.subjects_n`, `stats.neuroimaging.fmri.*`,
`stats.physiology.{ecg,respiration,plethysmograph,eda}.*` and `subjects[*].status` are
recomputed by CI on every PR and on every push to `main` (`.github/workflows/stats-pr.yml` /
`stats-main.yml`), driven by `analysis/run_statistics.sh` and
`docs/update_dataset_stats.py`. Edit the underlying data or the pipeline, not these fields
directly — a manual edit will simply be overwritten by the next PR's stats check.
Physiology hours are *usable* hours per stream (Σ run duration × the fraction of valid
windows in the physprep QC), written only for datasets with raw physio in their BIDS tree;
`tasks.*` fields filled by a `source: $FMRI` marker are also CI-written.
`physiology.eye_tracking`, and physiology of datasets without raw physio, stay hand-set.
`update_dataset_stats.py` never overwrites the `partial` / `pending` /
`collected_not_released` statuses, so those remain hand-set. Everything else in
`dataset_info.yaml` (`tasks`, `modalities`, notes, etc.) is untouched by the
pipeline and remains fully hand-maintained.

`stats-main.yml` also runs `invoke refresh` (which rebuilds only the datasets whose
source repos changed, tracked in `output_data/SOURCE_STATE.json`; the first run, or any
change to the pipeline code, rebuilds everything) and pushes its outputs, including
the release dashboard published at <https://stats.cneuromod.ca>, to
`cneuromod.all.statistics`. It needs every source tree and the S3-backed timeseries index,
so it refuses to run without the `CNEUROMOD_BOT_S3_ACCESS_KEY` / `CNEUROMOD_BOT_S3_SECRET_KEY`
secrets (passed as `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`) rather than push a degraded
dashboard.

## Submodule structure

| Path | Type | GitHub repo |
|---|---|---|
| `anat/bids` | BIDS raw | `courtois-neuromod/anat` |
| `anat/smriprep` | sMRIPrep derivative | `courtois-neuromod/anat.smriprep` |
| `anat/smriprep.longitudinal` | sMRIPrep longitudinal | `courtois-neuromod/smriprep.longitudinal` |
| `anat/freesurfer` | FreeSurfer | `courtois-neuromod/anat.freesurfer` |
| `anat/freesurfer.longitudinal` | FreeSurfer longitudinal | `courtois-neuromod/anat.freesurfer_longitudinal` |
| `anat/atlases` | Atlases | `courtois-neuromod/anat.atlases` |
| `anat/pycortex` | PyCortex surfaces | `courtois-neuromod/anat.pycortex` |
| `floc/bids` | BIDS raw | `courtois-neuromod/floc` |
| `floc/fmriprep` | fMRIPrep | `courtois-neuromod/floc.fmriprep` |
| `floc/mriqc` | MRIQC | `courtois-neuromod/floc.mriqc` |
| `floc/rois` | ROIs | `courtois-neuromod/floc.rois` |
| `friends/bids` | BIDS raw | `courtois-neuromod/friends` |
| `friends/fmriprep` | fMRIPrep | `courtois-neuromod/friends.fmriprep` |
| `friends/mriqc` | MRIQC | `courtois-neuromod/friends.mriqc` |
| `friends/physprep` | PhysPrep | `courtois-neuromod/friends.physprep` |
| `gamepad/bids` | BIDS raw | `courtois-neuromod/gamepad` |
| `gamepad/fmriprep` | fMRIPrep | `courtois-neuromod/gamepad.fmriprep` |
| `harrypotter/bids` | BIDS raw | `courtois-neuromod/harrypotter` |
| `harrypotter/fmriprep` | fMRIPrep | `courtois-neuromod/harrypotter.fmriprep` |
| `harrypotter/physprep` | PhysPrep | `courtois-neuromod/harrypotter.physprep` |
| `hcptrt/bids` | BIDS raw | `courtois-neuromod/hcptrt` |
| `hcptrt/fmriprep` | fMRIPrep | `courtois-neuromod/hcptrt.fmriprep` |
| `mario/bids` | BIDS raw | `courtois-neuromod/mario` |
| `mario/fmriprep` | fMRIPrep | `courtois-neuromod/mario.fmriprep` |
| `mario/physprep` | PhysPrep | `courtois-neuromod/mario.physprep` |
| `movie10/bids` | BIDS raw | `courtois-neuromod/movie10` |
| `movie10/fmriprep` | fMRIPrep | `courtois-neuromod/movie10.fmriprep` |
| `movie10/mriqc` | MRIQC | `courtois-neuromod/movie10.mriqc` |
| `movie10/physprep` | PhysPrep | `courtois-neuromod/movie10.physprep` |
| `retinotopy/bids` | BIDS raw | `courtois-neuromod/retinotopy` |
| `retinotopy/fmriprep` | fMRIPrep | `courtois-neuromod/retinotopy.fmriprep` |
| `retinotopy/prf` | pRF analysis | `courtois-neuromod/retinotopy.prf` |
| `shinobi/bids` | BIDS raw | `courtois-neuromod/shinobi` |
| `shinobi/fmriprep` | fMRIPrep | `courtois-neuromod/shinobi.fmriprep` |
| `shinobi/mriqc` | MRIQC | `courtois-neuromod/shinobi.mriqc` |
| `shinobi/physprep` | PhysPrep | `courtois-neuromod/shinobi.physprep` |
| `shinobi/training` | Training data | `courtois-neuromod/shinobi_training` |
| `things/bids` | BIDS raw | `courtois-neuromod/things` |
| `things/fmriprep` | fMRIPrep | `courtois-neuromod/things.fmriprep` |
| `things/mriqc` | MRIQC | `courtois-neuromod/things.mriqc` |
| `things/behaviour` | Behaviour | `courtois-neuromod/things.behaviour` |
| `things/glm` | GLM | `courtois-neuromod/things-glm` |
| `things/glmsingle` | GLMsingle | `courtois-neuromod/things.glmsingle` |
| `floc/dash` | Dashboard | `courtois-neuromod/floc.dash` |
| `friends/dash` | Dashboard | `courtois-neuromod/friends.dash` |
| `mario/dash` | Dashboard | `courtois-neuromod/mario.dash` |
| `mario3/dash` | Dashboard | `courtois-neuromod/mario3.dash` |
| `mariostars/dash` | Dashboard | `courtois-neuromod/mariostars.dash` |
| `movie10/dash` | Dashboard | `courtois-neuromod/movie10.dash` |
| `ood/dash` | Dashboard | `courtois-neuromod/ood.dash` |
| `retinotopy/dash` | Dashboard | `courtois-neuromod/retinotopy.dash` |
| `shinobi/dash` | Dashboard | `courtois-neuromod/shinobi.dash` |
| `things/dash` | Dashboard | `courtois-neuromod/things.dash` |

### `dash` asset (dashboards)

`<dataset>/dash` is a plain-git submodule (no annex, not a DataLad dataset) of the repo that
builds that dataset's interactive dashboard, documented in the root `DASH.md`. A dashboard can
be built locally (for the players, on the full dataset at reduced quality); its public demo is
served online. The demo URL is
**derived**, never hand-set: `https://dash.cneuromod.ca/<dataset>/` (`_DASH_BASE_URL` in
`docs/source/_ext/constants.py`). Registering the submodule is all it takes for the dataset's
**Assets** row and the global Assets table to link the dashboard; do not add dashboard URLs to
`dataset_info.yaml`.
