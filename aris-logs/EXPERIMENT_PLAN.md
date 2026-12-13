# ARIS experiment-plan

Frozen: 2026-12-13, before pilot results. Primary target: faithful restoration of controlled missing spans in already skeletonized raster line drawings.

## Data and splits
Fetch first 80 recognized examples in each of flower, butterfly, fish, bicycle, cat (400 sources). Sort source IDs by SHA256('split-v1:'+ID), allocate 20/category development and 60/category test. The same source never occurs in both partitions. Public data are CC BY 4.0. Prefix sampling is a limitation, not a random global sample.

Render reference curves on a 256x256 grid with fixed padding and skeletonize. Draw deletion sites uniformly from eligible degree-two skeleton pixels, away from original junctions/endpoints to define unambiguous two-arm targets. Do not choose sites using predictor scores or success. Reject and log sites that do not create exactly two local endpoints. Use up to three separated sites per drawing, deletion radii 2/4/6 and seeds 0/1/2. Store actual accepted counts, including skipped/no-gap examples. Intact controls use every test source with no deletions.

## Compared methods
1. No repair.
2. Morphological closing (union of four line-oriented kernels; evaluate created endpoint paths, plus pixel/CC metrics). Revised during pre-experiment code sanity: disk closing is ineffective on one-pixel curves.
3. Endpoint-exclusive nearest-distance greedy.
4. Tangent-score greedy.
5. Tangent-score maximum-weight matching (same absolute score threshold, no ambiguity-margin abstention).
6. Mutual-best tangent matching with same confidence threshold (strong selective baseline).
7. Proposed conservative matching: directional gate, obstacle gate, candidate-margin abstention, maximum-weight endpoint matching, and selected-bridge crossing rejection.
8. Component ablations: remove margin; remove obstacle/crossing.

Distances, tangent support and angle threshold selected on development only from a small fixed grid. All test results retained even when unfavorable. Operating-point sweeps are reported separately from fixed validation-selected settings; never choose threshold based on test F1.

## Metrics and uncertainty
Exact endpoint-pair TP/FP/FN for induced two-arm targets; precision/recall/F1, false bridges per drawing, gap recovery, intact false-bridge rate, component-count error, pixel F1, runtime. Morphological closing lacks explicit pairs; evaluate connectivity of existing endpoint neighborhoods and report this representation difference. Show precision--recall and matched-coverage observations. Aggregate TP/FP/FN before computing micro metrics; paired bootstrap over source drawing IDs (all severities/seeds grouped) for differences. Report per-category and severity results, not only pooled mean.

## Milestones
M0: meaningful unit checks (straight broken segment, naturally independent endpoints, endpoint exclusivity, original preservation, no GT inference inputs).
M1: development pilot and parameter freeze.
M2: full held-out test, all corruption seeds/severities, intact controls.
M3: confidence sweep, ablations, timing, SVG and failure examples.
M4: independent code/results review, fix correctness defects and rerun affected experiments; truthful paper in CVPR 2026 template.

Estimated cost: CPU tens of minutes; no model training. Primary claims may be rejected; negative findings remain reportable. Synthetic dropouts do not establish natural-scan performance or a new CVPR-level algorithm.

## Pre-test code-review amendments
The initial exploratory developmental sweep was excluded after an independent review found a corruption disk could also erase an entire nearby cycle. Every deletion must now remove exactly one connected, degree-two open path with two ends. The same geometric-only validity rule applies to all methods and does not inspect model scores. Add universal added/off-reference-pixel, changed-image, and component-change metrics: pair FP alone misses morphological endpoint-to-interior changes. Restricted pair metrics for closing must be labeled accordingly. Initial development files are archived separately and corrected development outputs are regenerated; no held-out result existed when these amendments were made.
