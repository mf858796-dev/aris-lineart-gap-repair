# Proposal review 01: conservative line-art endpoint repair

Review date: 2026-12-13. This is a separate same-family AI reviewer, not an independent model architecture or human reviewer. No experimental results were supplied or assessed.

## Decision

Proceed as a modest, reproducible coursework empirical paper. The proposed cues are established geometry and perceptual grouping ingredients, so the current proposal does not support a claim of a new general contour-completion algorithm or CVPR-level novelty. A defensible question is: **When repairing small raster dropout gaps, does a conservative endpoint-connection rule improve the precision–coverage tradeoff over equally tuned simple repair rules, and at what cost in missed repairs?** The paper must distinguish this restricted task from semantic completion, extracting line art from photographs, and complete vectorization.

## Closest primary literature and novelty risk

1. Yin, Liu, Lin, Vining, Rhodin, and Sheffer, *Detecting Viewer-Perceived Intended Vector Sketch Connectivity*, ACM TOG / SIGGRAPH 2022. Author PDF: https://www.cs.ubc.ca/labs/imager/tr/2022/SketchConnectivity/SketchConnectivity.pdf . Author implementation and data entry point: https://github.com/enjmiah/SketchConnectivity . This is the strongest nearby work: end-to-end and T-junction classification from local geometry and context, combined with global decisions. Its task is broader and its supervision differs, but its existence prevents presenting local geometry plus contextual rejection as a new conceptual direction. At minimum discuss it carefully and attempt a limited compatible baseline or a real annotated end-to-end evaluation. If it cannot be run, document environment and input mismatch rather than implying the method was beaten.
2. Liu, Rosales, and Sheffer, *StrokeAggregator: Consolidating Raw Sketches into Artist-Intended Curve Drawings*, TOG / SIGGRAPH 2018. https://www.cs.ubc.ca/labs/imager/tr/2018/StrokeAggregator/ . This concerns consolidation rather than the exact dropout task; cite as neighboring sketch processing, not a direct baseline requiring equivalent supervision.
3. Williams and Jacobs, *Stochastic Completion Fields: A Neural Model of Illusory Contour Shape and Salience*, Neural Computation 9(4), 1997. Author paper: https://www.cs.unm.edu/~williams/lance-1997-1.pdf . Proximity and good continuation have a long history. Do not claim their introduction here or describe tangent continuity as unprecedented.
4. Official QuickDraw data description: https://github.com/googlecreativelab/quickdraw-dataset/blob/master/README.md . Simplified vectors are resampled and RDP simplified; their stroke endpoints and corners are not untouched raw pen trajectories. Record which representation is used. Dataset drawing identities and licenses must be preserved.

This was a brief targeted primary-source check, not an exhaustive novelty search. Treat novelty as unproven beyond the explicitly restricted empirical contribution.

## Minimum credible design

- Use at least three conditions: uncorrupted drawings with no artificial gap; localized deletions on public drawings; independently generated curves with different curvature and density. A few qualitative scans only demonstrate execution, not real-data performance.
- Fix drawing IDs, split IDs, corruption seeds, parameter grids, metrics, and the primary endpoint before inspecting test results. Select all parameters on validation, then freeze. Save this decision in the repository.
- Split by original source drawing BEFORE applying corruptions. All variants of one drawing belong to one split. Repeated corruptions are not independent samples. Prefer category-held-out testing as a supplementary stress test, but make no category generalization claim without it.
- For a feasible initial scale, hundreds of source drawings across several categories and multiple deletion lengths are more informative than thousands of near-identical lines. Publish exact counts after exclusions and confidence intervals, not an unsupported power claim.
- Stratify by gap length, curvature, endpoint crowding, distance to intersections, and stroke density. Include near-miss distractors and deliberately ambiguous endpoint arrangements. Report eligibility and exclusions.
- If the corruption generator chooses only cases satisfying the proposed tangent and obstacle rules, results are circular. Sample deletion locations independently of those rules; reject only genuinely undefined labels or unrenderable examples with method-independent criteria.
- Treat deleting near an existing crossing carefully: raster foreground from another stroke may keep the gap connected. Ground-truth repair labels should come from vector provenance but be consistent with the raster input; keep difficult overlaps as a separate stratum rather than quietly removing all of them.
- No algorithm may access deletion masks, original vector stroke identity, original coordinates, true gap count, or ground-truth tangents. Those are evaluation metadata only. Apply identical raster skeleton and endpoint extraction to every endpoint baseline. Endpoint detection failure must count in the end-to-end recall.
- Explain if the input is already a skeleton. A skeleton-input benchmark cannot substantiate claims about robustness to scans or complete raster vectorization.

## Strong feasible baselines

1. No repair: essential for measuring harm to intact drawings and for image metrics dominated by original foreground.
2. Morphological closing using validation-tuned disk sizes. Consider oriented line closing if practical. Tune on the same validation objective and disclose its nonselective behavior.
3. Endpoint nearest-neighbor distance with the same maximum candidate distance and endpoint-exclusive greedy selection.
4. Distance plus tangent compatibility, same bridge construction and same endpoint exclusivity. This is likely the most revealing simple baseline.
5. Mutual nearest-neighbor or ratio/margin abstention applied to baseline 3 or 4. Without this baseline, a result attributed to the proposed system may be explained solely by rejecting more cases.
6. If feasible, maximum-weight matching with a rejection/dummy option using the same scores. This checks whether endpoint-exclusive greedy decisions are causing avoidable failures. Do not describe greedy matching as a globally optimal solution.

Equalize what each comparison is intended to isolate. All endpoint methods should share tangent estimation, rasterization, maximum radius, and bridge interpolation when evaluating selection rules. A separate straight versus Hermite bridge comparison can test interpolation. Each method needs its own validation tuning; one method's preferred default is not a fair universal threshold.

## Metrics and statistical unit

Primary metric should reflect **correct gap connections**, not full-image IoU alone. Match predicted endpoint pairs to known cut pairs using a stated spatial tolerance and one-to-one assignment, then report precision, recall, F1, false bridges per source drawing, and abstention/coverage. Publish raw TP/FP/FN counts and the zero-prediction convention. If endpoint pairs cannot be matched reliably, provide a separate endpoint-localization diagnostic and evaluate raster additions as a fallback without calling this topology accuracy.

For geometric fidelity, evaluate the added pixels against deleted foreground using a small fixed tolerance and report repair-only precision/recall. Full-image IoU/PSNR are secondary: copying the input already scores highly when only a small portion is deleted. A false bridge connecting two wrong fragments can have tiny pixel cost but large topological cost. Conversely a geometrically plausible curve can differ slightly from the original path; distinguish connection correctness from pixel correctness.

Count false changes on intact drawings. Report component-count error or connectivity errors as supplementary checks, recognizing that QuickDraw overtracing and raster crossings make component count alone insufficient. Runtime should include skeletonization and endpoint extraction and state CPU, thread count, image size, and timing aggregation.

Use a paired bootstrap over ORIGINAL DRAWINGS, carrying their corruption variants together. Confidence intervals based on individual pixels, endpoint candidates, or repeated deletions would give misleadingly narrow uncertainty. Pre-specify one primary comparison and avoid presenting a small favorable subset as the principal result.

## Mandatory ablations and threshold analysis

- Remove obstacle rejection, remove crossing rejection, remove ambiguity abstention, and remove tangent scoring one at a time.
- Include the same conservative threshold sweep for the distance+tangent baseline and proposed method. Compare precision at matched coverage or recall, or give a precision–recall/coverage curve. High precision achieved by repairing almost nothing is not an algorithmic advance.
- Report at least one failure panel: curved gaps rejected, near-parallel wrong pairs, natural pen endpoints mistakenly joined, corners with unreliable tangents, and genuine crossing repairs blocked by a crossing veto.
- Keep the main claim narrow if gains occur only at short, nearly straight gaps. Failure to beat the best simple baseline is a valid outcome; revise the contribution to an empirical analysis rather than inventing a positive finding.

## Reproducibility and writing

Provide runnable commands from a clean environment, pinned dependencies, data downloader with checksums and drawing IDs, split/config files, raw per-drawing results, aggregation script, figure generation, and seeds. A minimal meaningful test should verify no deleted-region metadata enters prediction and that an intact ambiguous example can be left unchanged. Avoid tests that merely duplicate the implementation.

Give actual measured results only. Until experiments finish, tables must be absent or explicitly marked as planned; never synthesize plausible numbers. Record ARIS stages and reviewer interventions, citing the ARIS repository as tooling rather than scientific evidence for the method. Disclose the same-family nature of this review. The completed paper needs related work, input/output assumptions, all thresholds, evaluation exclusions, limitations, data licenses, and the actual accessible GitHub URL. Do not claim CVPR acceptance, arXiv publication, or external peer review from use of a template.

## Main risks ordered by severity

1. Rediscovering a substantially addressed task without acknowledging SketchConnectivity.
2. Circular synthetic deletion and evaluation rules favoring the proposed geometry.
3. Precision gains obtained entirely by reduced coverage.
4. Ground-truth vectors leaking into prediction or preprocessing.
5. Treating correlated deletion variants as independent samples.
6. Presenting repair as line extraction or vectorization without evaluating either.

Recommendation: implement the common simple baselines and validation protocol first. Freeze the primary question and metrics before tuning the proposed constraints. Keep the resulting claims proportional to the measured evidence.
