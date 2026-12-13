# When Not to Close a Gap

**Conservative Endpoint Repair for Raster Line Art** — an ARIS-assisted, reproducible coursework experiment, formatted with the official CVPR 2026 author kit. This is not a claim of CVPR acceptance or a state-of-the-art general vectorizer.

Repository: https://github.com/mf858796-dev/aris-lineart-gap-repair

## Deliverables

- `paper/main.pdf`: English paper with complete main results and supplementary tables.
- `src/`: inference, public-data preparation, controlled corruption, evaluation, bootstrap, operating-point sweeps, SVG export and figures.
- `results/test_group*.csv`: all valid per-case held-out results, including corruption targets/centers/rejection audit.
- `results/summary.json`: exact unrounded aggregates and source-cluster bootstrap intervals.
- `results/sweep_*.csv`, `operating_points.json`: fixed-grid descriptive operating-point experiment.
- `results/dev_*.csv`, `development_grid.json`, `configs/selection.json`: full development selection record.
- `results/examples/`: readable PNG comparisons and editable SVG polylines.
- `aris-logs/`, `review-stage/`, `third_party/ARIS_*`: actual workflow instructions, provenance, independent reviews, fixes and execution records.

## What was actually tested

400 public QuickDraw sources in five categories; 100 development and 300 test drawings, split before corruption. Each test source has three radii and three corruption seeds, producing 2,700 damaged cases (8,100 induced simple-path gaps), plus 300 intact controls per method. No model is trained. Inference uses only observed binary raster pixels; original trajectories and deletion labels are used solely for rendering, corruption and evaluation.

CER reaches **93.74% pair F1**, versus **92.55%** for the tuned tangent baseline, with a source-paired 95% bootstrap F1-difference interval **[0.51, 1.86] percentage points**. This does not imply dominance: CER's precision is slightly lower at independently selected settings; it still changes **20% of intact drawings** and restores **66.28% of removed pixels**. All unfavorable categories and ablations are included. Global matching does not improve the selected baseline counts. The method does not solve natural-scan extraction, semantic completion, original pen routing, or smooth-curve vectorization.

## Reproduce (Python 3.12 tested)

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python src/prepare_data.py
python src/run_suite.py dev
python src/run_suite.py test
python src/sweep.py
python src/analyze.py
python src/qualitative.py
python src/method_figure.py
python src/appendix_tables.py
```

`requirements-lock.txt` records the actual environment (including optional PDF tooling); minimal runtime packages are in `requirements.txt`. Results include core source hashes and parameters. Complete per-case targets are never passed to `repair.infer`. Do not select configurations on test performance. Operating-point sweeps are descriptive and do not replace frozen development-selected headline settings.

The benchmark runs six CPU workers. CPU inference takes milliseconds per case; total reproduction also includes data conversion, corruption and metrics. Runtime comparisons are not optimized serial latency claims.

Development optima for the ablations in `selection.json` are exploratory records. Both held-out ablations inherit CER's configuration, as recorded in `test_group1.json`. The released source archive was extracted into an independent directory: all seven regression tests, source hashes, 27,000 held-out rows and recomputed summary passed; the recompiled nine-page PDF has identical text. See `results/package_validation.json`.

## Compile the paper

From `paper/`, run `tectonic main.tex`, or use `pdflatex main.tex; bibtex main; pdflatex main.tex; pdflatex main.tex`. The local `cvpr.sty` and `ieeenat_fullname.bst` are the official CVPR2026-v1(latex) files. Required vector figures are in `figures/`. The bibliography is verified; actual author details remain anonymous for this coursework copy.

## ARIS workflow and review independence

The project follows **experiment-plan → experiment-bridge → independent code/results review → fixes → experimental paper** using archived ARIS Codex skills from upstream commit `ae2e4ae49d12ed8cce01f4927c43c7ade97271df`. `third_party/ARIS_PROVENANCE.json` gives source paths/hashes. This uses ARIS as a Markdown research workflow in Codex; it is not a fabricated ARIS-CLI execution trace.

Independent fresh Codex reviewers checked proposal novelty, the implementation and completed results. They found real bugs (including a deletion affecting an unrelated cycle and half-pixel bridge crossings) that were fixed before held-out execution. Review independence is **same-family**, and acceptance status remains **provisional**. No cross-family acceptance or course staff score is claimed.

## Data, attribution and limitations

QuickDraw simplified trajectories are supplied by Google and contributors under **CC BY 4.0**: https://github.com/googlecreativelab/quickdraw-dataset . The included subset retains public source IDs and geometry but omits location/time metadata. `data/manifest.json` records source-stream prefix sampling, split IDs and hashes. The subset is reproducible but not a random sample of all QuickDraw data.

The controlled deletion task intentionally excludes ambiguous junction neighborhoods. It does not establish natural-gap accuracy. The official SketchConnectivity annotation archive returned 404 during this study; no results for that unavailable dataset are fabricated. Its original task is cited as close prior work, not claimed as our invention.

All outputs, including failures, are attributable to the actual released code. Earlier development-only pilot files affected by the documented corruption bug are excluded from valid results; the correction and final hashes are logged. No private workspace scans, account credentials or API keys are included.

Code is released under the MIT license; data and third-party templates retain their respective licenses/notices.
