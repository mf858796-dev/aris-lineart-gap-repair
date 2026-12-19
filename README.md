# When to Repair a Line Drawing and Which Gaps to Close

[Read the English paper](paper/main.pdf) · [LaTeX source](paper/main.tex) · [Experiment plan](aris-logs/EXTENSION_PLAN.md) · [中文使用说明](交付说明.md)

This repository contains a CPU implementation of endpoint repair, a command line tool for tracing high-contrast images to SVG, and two controlled experiments. The paper uses the CVPR 2026 author kit.

![The image gate closes an intentional opening in the cat but recovers a deleted connection in the flower.](figures/gate_examples.png)

Both gates find a confident bridge elsewhere in each drawing. The **pair gate** leaves weaker candidates open. The **image gate** also accepts the weaker bridges shown in orange and green. The reference shows why that extra connection hurts in the first example and helps in the second. Crops are from QuickDraw drawings by Google and contributors, licensed under CC BY 4.0.

## Try a drawing

Use Python 3.12 from the repository root. On Windows PowerShell, run the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/lineart.py results/extension/example_3.png output --mode image --level 5 --already-thin
```

On Linux or macOS, activate the environment with `source .venv/bin/activate` after creating it. Then use `python` in place of the Windows interpreter path. All remaining examples assume an activated environment.

The bundled flower produces **three bridges and 21 added pixels**. Compare your [change overlay](results/demo/changes.png), [editable SVG](results/demo/drawing.svg) and [bridge coordinates](results/demo/bridges.json) with the saved outputs. The overlay marks all additions in orange, regardless of correctness.

For your own dark-on-light drawing, start with the pair gate and inspect the overlay. The program preserves the input dimensions and uses Otsu thresholding and thinning by default.

```sh
python src/lineart.py sketch.png output --mode pair --level 5
```

| Mode | What it does |
| --- | --- |
| `none` | Extracts and traces the centerline without adding any bridges. |
| `cer` | Applies direction, margin and contact checks. This is the default. |
| `pair` | Keeps only individual CER bridges above the cutoff. |
| `image` | Keeps every CER bridge if any one of them exceeds the cutoff. |

Use `--light-ink` for bright strokes on dark paper, `--threshold 150` for a manual intensity limit after polarity correction, and `--already-thin` only for a one-pixel skeleton. Calibrated modes accept nominal levels 1, 5 or 10. The maximum bridge length is 18 pixels. The calibration is specific to the scale and distribution of the 256 × 256 sketch benchmark.

The output folder receives `skeleton.png`, `repaired.png`, `changes.png`, `drawing.svg` and `bridges.json`. A subsequent run in the same folder replaces these files. JSON coordinates use zero-based (x, y). Experiment CSVs store (row, column). The SVG follows discrete centerlines, merges collinear steps and preserves isolated pixels. It does not estimate original stroke widths or pen order.

## What the measurements show

The [initial experiment](results/summary.json) covers 100 development and 300 test drawings, with 8,100 induced gaps. CER obtains 93.74% pair F1 versus 92.55% for a tuned tangent baseline. It still changes 60 of 300 intact drawings and recovers 66.28% of deliberately removed pixels.

The [follow-up](results/extension/summary.json) uses a separate 200 intact drawings to set thresholds and another 300 to test. No drawing ID repeats across these four sets. Both 5% gates modify the same 15 intact test drawings. Their editing burden differs.

| QuickDraw follow-up | Intact drawings edited | Pixels added on intact inputs | One-gap F1 | Three-gap F1 |
| --- | ---: | ---: | ---: | ---: |
| Ungated CER | 59 / 300 | 499 | 88.47% | 94.96% |
| Pair gate, 5% | 15 / 300 | 83 | 81.35% | 82.79% |
| Image gate, 5% | 15 / 300 | 106 | 76.79% | 92.74% |

The image-minus-pair F1 difference is −4.56 points for one gap and +9.95 points for three. In the 287-icon Feather transfer check, no method in the follow-up edits any intact icon. The ungated method scores highest on three-gap icons, tied with the matched tangent baseline. Two three-dot icons have no eligible deletions. The added abstention rules can cost recall even when they offer no benefit on intact inputs.

The experiments remove isolated paths from skeletons. They do not test natural scan damage, photographic line extraction, or inferred artist intent. The [SVG check](results/extension/svg_audit.json) compares the rendered output with the repaired raster, so errors made at repair time remain in the vector output.

## Reproduce the results

The released data and predictions are included. Once dependencies are installed, the standard checks work offline.

```sh
python src/reproduce.py
```

This runs the tests, verifies source partitions, recomputes summary tables and paired intervals from released rows, regenerates the paper figures, and checks all follow-up decisions. It rewrites the derived files. To rerun the full inference, calibration and SVG experiments in a fresh copy, use the following command. It replaces the CSVs and timing measurements.

```sh
python src/reproduce.py --full
```

Six CPU workers are used for the parallel stages. Timings depend on the machine. The initial grid is selected on development F1 before dispatching the test runs. Both ablations inherit CER settings. Their independent development optima in `configs/selection.json` are retained for inspection only. The published code was also checked against the previous release in [the replay record](aris-logs/REPLAY.json).

| Evidence | Where to look |
| --- | --- |
| Initial grid and results | [Selection](configs/selection.json), [development grid](results/development_grid.json), [test and sweep CSVs](results/) |
| New data and cutoffs | [Split IDs and hashes](data/extension/manifest.json), [200 intact scores](results/extension/calibration.json) |
| Follow-up | [36,873 method rows](results/extension/cases.csv), [exclusions](results/extension/protocol.json), [estimates and intervals](results/extension/summary.json) |
| Post hoc checks | [Resampled calibration](results/extension/sensitivity.json), [vector readback](results/extension/svg_audit.csv), [example selection](results/extension/illustrations.json) |

To compile the paper, run `tectonic -X compile main.tex --keep-logs --keep-intermediates` from `paper/`. The author kit files are included. A first-time TeX installation may need to fetch packages. To check a local build, run `python src/validate_artifacts.py --tex-log` from the root. The minimal dependencies are in [requirements.txt](requirements.txt). The [environment snapshot](requirements-lock.txt) also lists optional PDF tooling.

To make a submission bundle from a Git checkout, run `python src/finalize_delivery.py`. The script packages the committed PDF, source ZIP and SHA-256 sums under `submission/<short-commit>/`, keeping each revision separate.

## Workflow and attribution

The initial study used ARIS planning, implementation and review instructions [pinned here](third_party/ARIS_PROVENANCE.json). The archived [internal review](review-stage/REVIEW_03_RESULTS.md) concerns the **initial** version only. The follow-up was designed after observing the initial intact damage rate. Its [protocol](aris-logs/EXTENSION_PLAN.md) distinguishes the primary contrast from exploratory diagnostics. See [revision notes](aris-logs/REVISION.md) for changes and remaining limitations.

- [QuickDraw](https://github.com/googlecreativelab/quickdraw-dataset) by Google and contributors is licensed under [CC BY 4.0](data/QUICKDRAW_LICENSE.txt). We selected trajectories, removed location and time metadata, rasterized the drawings, and created controlled deletions and visualizations.
- [Feather 4.29.2](https://github.com/feathericons/feather/tree/v4.29.2) by Cole Bemis and contributors is distributed under the [MIT license](data/extension/FEATHER_LICENSE.txt). We include skeletonized masks of the 287 icons. The archive digest and conversion are recorded in the manifest.
- Original implementation code uses the [MIT license](LICENSE). Third-party templates, data and workflow instructions retain their respective terms.
