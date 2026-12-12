# Dashboards

## Overview
Interactive dashboards that preview a dataset in the browser, with no download and no data access request. Each `<dset>.dash` repository builds the dashboard of one dataset, served at `https://dash.cneuromod.ca/<dset>/`. All dashboards are assembled in a single hub, [dash.cneuromod.ca](https://dash.cneuromod.ca), which also presents the datasets by cognitive category with their headline numbers.

Dashboards run on small demo samples (a few subjects, short clips). They are previews of the data, not a release channel: the datasets themselves are obtained as described in the access documentation.

## Outputs
There are two kinds of dashboards:
- **players** (`friends`, `movie10`, `ood`, `shinobi`, `mario`, `mariostars`, `mario3`): the stimulus video or gameplay replay, the parcellated BOLD signal on the brain (`cneuromod2026` timeseries, cortical surface and volume), physiology where it was recorded, and annotations (speech, scenes, game events, button presses), all played on one clock. Demo clips are short, silent, and blurred for copyrighted videos.
- **static viewers** (`floc`, `retinotopy`, `things`): brain maps in volume, cortical surface and flat-map views, with a tab outlining the paradigm. `floc` shows the category-selective ROIs and their t-maps, `retinotopy` the population receptive field maps and visual areas, and `things` the images that most strongly drive each face, place and body area.

-----------------

## Code
All dashboards build on the shared [`cndash`](https://github.com/courtois-neuromod/cneuromod.dash.code) package (repository `cneuromod.dash.code`): the build pipeline, the bundle format, the demo cutter and the player. A `<dset>.dash` repository only holds what is specific to its dataset (an adapter, a configuration and the tracked demo). The hub is built by [`cneuromod.dash`](https://github.com/courtois-neuromod/cneuromod.dash), which pins each `<dset>.dash` repository and copies its prebuilt demo.

Dashboards are built with [`invoke`](https://www.pyinvoke.org/) tasks. For example, to rebuild and serve one locally:
```bash
uv sync
uv run invoke fetch
uv run invoke run
uv run invoke serve
```
Task names and options differ between repositories (run `invoke --list`), and the `fetch` step needs CNeuroMod data access. See the `README.md` of each `<dset>.dash` repository for details.
