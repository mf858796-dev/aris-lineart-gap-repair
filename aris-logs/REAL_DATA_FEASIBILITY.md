# SketchConnectivity real-gap evaluation feasibility

Checked 2026-12-13. Read-only inspection of official repository, raw code, GitHub API, and HTTP availability. No data archive was downloaded and no experiment was performed.

## Outcome

**Technically feasible to evaluate an annotated endpoint-endpoint subset with a small pure Python reader, but the official dataset archive is currently inaccessible (HTTP 404).** This is an availability blocker rather than a fundamental C++ requirement. Do not report this dataset as evaluated or its licenses as verified.

## Exact official sources

- Repository: https://github.com/enjmiah/SketchConnectivity
- README: https://raw.githubusercontent.com/enjmiah/SketchConnectivity/main/README.md
- Dataset URL linked by README: https://www.cs.ubc.ca/labs/imager/tr/2022/SketchConnectivity/SketchConnectivityData.zip
- Per-drawing licensing and input list, INSIDE that archive: `data/inputs_train+validate.yml`.
- Training metadata, INSIDE that archive: `data/METADATA-train.yml`.
- Annotations, INSIDE that archive: `data/human-annotations/` (individual names cannot be verified without archive).
- Drawing paths assembled by training script: `<data-root>/<category>/<id>.vec`.
- Loader: https://raw.githubusercontent.com/enjmiah/SketchConnectivity/main/tools/train_junction_classifier.py
- Annotation semantics: https://raw.githubusercontent.com/enjmiah/SketchConnectivity/main/python/sketching/junc_classify.py
- Junction serialization: https://raw.githubusercontent.com/enjmiah/SketchConnectivity/main/python/sketching/junction.py

The official repository tree does not include the external `data` archive. An author account repository listing did not show a separate data repository. The single public issue concerns result regeneration and supplies no alternate archive link.

## Live availability checks

Actual PowerShell `Invoke-WebRequest` GET and HEAD requests to the dataset URL returned HTTP 404. The following variants also returned 404: `https://cs.ubc.ca/.../SketchConnectivityData.zip` and `http://www.cs.ubc.ca/.../SketchConnectivityData.zip`. Official `supplementary.zip` and `SketchConnectivity.pdf` URLs also returned live 404. A search engine can still display cached paper content; cached discoverability does not establish data availability.

This report does not establish that the dataset has been permanently removed. Save the failure in the paper's limitations or reproducibility notes if the archive remains unavailable. Do not manufacture an endpoint dataset from cached example figures and call it the original benchmark.

## Formats established from official code

Drawings use VPaint XML `.vec` files. Strokes have an `edge` element with `curve` attributes containing samples, e.g. `xywdense(SAMPLING X0,Y0,WIDTH0 X1,Y1,WIDTH1 ...)`; time-bearing variants use `xywtdense` with X,Y,width,time samples. This appears amenable to Python XML and numeric parsing, but indexing must be verified against a real file: annotation stroke indices refer to the loaded drawing's stroke order, which may differ from XML IDs or order if nonstroke edges exist.

Annotations are JSON5 (the loader calls `json5.load`) with top-level `junctions`. A junction contains `points`, `type`, and optional `is_weak` and `probability`. Each point is a `[stroke_index, normalized_arclength]` pair. Endpoint values are approximately 0 (head) and 1 (tail); the classifier loader uses <0.01 and >0.99 for endpoint recognition in full annotations. Type `r` represents end/end-style junctions, and `t` represents T-junctions. High-valence junctions can contain more than two points.

Important: annotations have **complete and partial** modes. If only positive labels are supplied, the official loader treats the list as complete and absent junctions as negative. If accepted and rejected files are both supplied, unknown candidates remain UNKNOWN. Weak junctions and inconsistent labels also become UNKNOWN. The top-level `junctions_ignore` identifies ignored strokes. A new evaluator must preserve these distinctions; treating every unlisted pair as a negative in partially annotated files would be wrong.

## License status

The source under `src`, `python`, and `tools` is Apache-2.0, as stated by the README and https://raw.githubusercontent.com/enjmiah/SketchConnectivity/main/LICENSE . **The drawings have separate per-drawing licenses.** The README directs readers to `data/inputs_train+validate.yml`; that file is not available in the public repository tree and could not be inspected. Therefore no blanket dataset license is established. If the archive becomes accessible, read and retain each selected drawing's attribution/license before redistribution, including qualitative figures.

## Can raster-only matching avoid full C++?

Yes in principle, with a restricted and explicitly described protocol:

1. Parse the original VEC strokes without geometric alteration and their annotation identities. Rasterize all visible strokes using a fixed recorded scale and width rule. Feed ONLY the raster to the repair algorithm; keep vector identities and labels evaluation-only.
2. Extract annotations representing unambiguous, nonweak endpoint-endpoint pairs with two endpoints. For high-valence or T junctions, either implement their semantics correctly or exclude them from a clearly named restricted subset. Log all exclusions and counts. Report a full endpoint detectability upper bound separately.
3. Map predicted raster endpoint pairs onto annotated vector endpoints with a fixed pixel tolerance and one-to-one assignment. A source vector endpoint may disappear during rasterization because of width overlap; record such cases rather than silently treating them as success.
4. Preserve original candidate label coverage: score only explicitly known pairs for partial annotations. Predictions involving UNKNOWN labels should be reported as unscored, not FP. Complete annotations allow a broader FP evaluation after ignored strokes are handled.
5. Keep all pixels for context even when only a restricted annotation subset is scored. Masking out other strokes would simplify the task using label knowledge.
6. Freeze parameters selected on QuickDraw validation and evaluate this real-gap subset without retuning, or reserve a documented drawing-disjoint real validation split. The subset is secondary evidence, not a directly comparable reproduction of the original vector-native method.

The full author's inference baseline does require `_sketching` C++ bindings and additional dependencies. README explicitly lists Gurobi (licensed), Eigen, fmt, spdlog, zlib, Cairo, and GLM. Merely reading JSON/VEC and evaluating a new raster method does not inherently require these libraries. Do not claim the original baseline was implemented by loading its pickled classifier alone: it relies on C++ geometric feature extraction and global decisions.

## Recommended action now

Proceed with the registered QuickDraw synthetic-deletion experiment and intact controls; record real-data unavailability honestly. If another legitimately licensed real-gap dataset or author mirror is found, add the secondary evaluation with its actual scope. Otherwise keep real unannotated drawings qualitative and explicitly avoid quantitative real-gap or semantic-connectivity claims.
