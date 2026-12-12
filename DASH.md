# Dashboards

## Overview
Interactive dashboards to browse a dataset in the browser. Each `<dset>.dash` repository builds the dashboard of one dataset. A dashboard exists in up to two forms:
- a **local dashboard**, built and served on your own machine from the data you have access to. For the players (see below) it covers the full dataset, at a quality reduced to keep it light: downscaled video, parcellated rather than voxelwise BOLD, downsampled physiology.
- a **public demo**, served at `https://dash.cneuromod.ca/<dset>/` with no download and no data access request. For the players it is a small sample cut from the local dashboard: one subject, a few short clips. All public demos are assembled in a single hub, [dash.cneuromod.ca](https://dash.cneuromod.ca), which also presents the datasets by cognitive category with their headline numbers.

Neither form is a release channel: the datasets themselves are obtained as described in the access documentation.

## Outputs
There are two kinds of dashboards:
- **players** (`friends`, `movie10`, `ood`, `shinobi`, `mario`, `mariostars`, `mario3`): the stimulus video or gameplay replay, the parcellated BOLD signal on the brain (`cneuromod2026` timeseries, cortical surface and volume), physiology where it was recorded, and annotations (speech, scenes, game events, button presses), all played on one clock. Built locally, a player can cover every run of every subject. The public demo keeps a few short, silent clips, blurred for copyrighted videos.
- **static viewers** (`floc`, `retinotopy`, `things`): brain maps in volume, cortical surface and flat-map views, with a tab outlining the paradigm. `floc` shows the category-selective ROIs and their t-maps, `retinotopy` the population receptive field maps and visual areas, and `things` the images that most strongly drive each face, place and body area. The site built locally is the one published.

-----------------

## Code
All dashboards build on the shared [`cndash`](https://github.com/courtois-neuromod/cneuromod.dash.code) package (repository `cneuromod.dash.code`): the build pipeline, the bundle format, the demo cutter and the player. A `<dset>.dash` repository only holds what is specific to its dataset (an adapter, a configuration and the tracked demo). The hub is built by [`cneuromod.dash`](https://github.com/courtois-neuromod/cneuromod.dash), which pins each `<dset>.dash` repository and copies its prebuilt demo.

Dashboards are built with [`invoke`](https://www.pyinvoke.org/) tasks. For example, to build and serve a local dashboard:
```bash
uv sync
uv run invoke fetch
uv run invoke run
uv run invoke serve
```
The `fetch` step needs CNeuroMod data access. For the players, `fetch` and `run` take a selection (subjects, sessions or segments), so the local dashboard can cover anything from one run to the full dataset, and `invoke run-demo` cuts the public demo from it. Task names and options differ between repositories (run `invoke --list`); see the `README.md` of each `<dset>.dash` repository for details.
