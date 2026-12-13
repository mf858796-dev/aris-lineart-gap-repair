# REVIEW 02 — fresh experiment-bridge code audit

Date: 2026-12-13. Reviewer: a separate Codex subagent from the same model family as the implementing agent. This is a provisional internal code review, not external cross-model acceptance, human peer review, or scientific validation of results.

**Final resolution:** the final pre-test code requirements are satisfied in the inspected files; no CRITICAL or MAJOR code-review blocker remains from this review. See the appended final resolution note. Earlier open-status text below is retained as historical review evidence.

## Interim disposition after implementation follow-up

The implementing agent corrected M1 and M2 after the raw findings below were written. The reviewer read the updated files and reran the unit suite: **7 tests passed**. There is **no identified CRITICAL defect** in the latest snapshot. **M3 remains an open MAJOR protocol/accounting requirement before the held-out run**: rejection reasons and complete corruption metadata are still not persisted. The historical findings and earlier hashes below are retained to make the review traceable.

- **M1 resolved for the reproduced defect:** every removal is now required to be one connected component whose removed pixels all have degree two in the current observed skeleton, whose internal degree is at most two, and whose removed graph has exactly two endpoints. The existing new-endpoint checks remain. The nearby-cycle regression passes. These checks are independent of predictor scores.
- **M2 addressed for the primary comparison:** evaluation now stores `added_pixels`, `off_reference_pixels`, `changed_image`, and `component_changed`, alongside component-count error and existing pixel counts. The intact morphology regression passes. The plan explicitly labels closing's pair measure as restricted and requires the universal changes to be reported. This makes a defensible comparison possible; it does not make closing's pair proxy exhaustive. Because all methods preserve the observed foreground, repair-only pixel statistics can be derived from these integer counts if documented correctly.
- The implementing agent reports that the old developmental sweep was archived and excluded, corrected development is being regenerated, and no held-out outcome had been accessed. This is an implementation-status statement supplied by that agent, not an independent audit of all execution history.
- The final launch condition is to persist M3 metadata, then finish/freeze development selection. Positive-margin matching redundancy and the remaining timing limitations below must be reflected in claims.

Latest inspected SHA256 values: `repair.py` = `e6e29e625d4bf70ca4d62f41d728871a01aed2cbc2c1fb78912ae5e7d25d4d4c`; `benchmark.py` = `f19c00bdc5a3e5cc15ceb7cdfb7104d3f33bee485c8f47ef4f400a1ec63770d3`; `prepare_data.py` = `e1348de978260686a7f19d18a1b097ff849492011fab9470db885667b8242bf9`; `test_repair.py` = `23b880f2781267aa44a3cd4988d1ebefe071be30275d11b588e22a938dd38ebb`; `EXPERIMENT_PLAN.md` = `75ff8f3e60729e816f6065c3301840db51a43c8e1d4b174572bc5be4a93d78f6`.

## Raw review scope and original decision

Reviewed `src/repair.py`, `src/benchmark.py`, `src/prepare_data.py`, `tests/test_repair.py`, and `aris-logs/EXPERIMENT_PLAN.md`, plus the current data manifest, default configuration, and development sanity-run metadata. The review did not launch a held-out benchmark, inspect held-out method outcomes, or edit implementation files. It ran the five existing unit tests, small synthetic diagnostic cases, and read-only source-identity/checksum checks.

**Decision: address the three open MAJOR issues below before the full held-out run. No CRITICAL GT leak or source-split violation was found in the reviewed execution path.** Several earlier defects were fixed by the implementing agent during review; their resolution is recorded separately below rather than silently removed from the history.

The final inspected snapshot hashes are:

| File | SHA256 |
|---|---|
| src/repair.py | e6e29e625d4bf70ca4d62f41d728871a01aed2cbc2c1fb78912ae5e7d25d4d4c |
| src/benchmark.py | 121d79341929512f117d2aec42d153e241160a724726531a5e9aea1898488219 |
| src/prepare_data.py | e1348de978260686a7f19d18a1b097ff849492011fab9470db885667b8242bf9 |
| tests/test_repair.py | dfd1320d9026e993d8befb236cc44c61e7cd929c996b42efa99a68fa23a38221 |
| aris-logs/EXPERIMENT_PLAN.md | c6818caf3d5174f42c3e334b8a772f153e18862584608a78ab820b3250f66aef |

## Original MAJOR findings, with latest resolution status above

### M1. A deletion can erase unrelated foreground that has no endpoint-pair label

Location: `src/benchmark.py`, `corrupt`, lines 24–40 in the reviewed snapshot.

Checking that a disk creates exactly two local endpoints is insufficient to establish that all removed foreground is one unambiguous two-arm span. An entire nearby degree-two cycle can be removed by the same disk. Such a component produces no new endpoints, passes the current distance-to-critical-pixels filter, and is absent from `targets`. The pair metric then describes only part of the image corruption. Pixel and component metrics assess extra unlabelled destruction for which the endpoint-only methods have no repair hypothesis.

Confirmed synthetic reproduction:

```python
s = np.zeros((256, 256), bool)
s[128, 20:236] = True
loop = [(131,128), (132,127), (132,129), (133,128)]
for p in loop:
    s[p] = True
out, targets, centers = corrupt(s, 6, 2, 'review-loop')
```

All four loop pixels have degree two. The accepted centers are `[[128,130], [128,189], [128,41]]`, the target count is three, and the entire loop is erased. Component counts are two before and four after: three line cuts plus disappearance of a complete component. The problem is a verified admissible counterexample, not a claim that its incidence in the held-out sample has been measured.

Required fix: for each candidate mask, inspect the actual foreground being removed. Require it to be a single connected degree-two path with exactly two boundary attachments, and verify those attachments correspond to the recorded new endpoint pair. Reject and count additional deleted components, full cycles, or other ambiguous removal topology. Keep this eligibility check independent of model scores, tangent agreement, obstacle acceptance, and whether a repair will succeed. Add a regression case that preserves/rejects the nearby closed cycle.

### M2. Morphological endpoint-pair FP is not a comparable measure of all false connections

Location: `src/repair.py`, closing branch, lines 106–120; `src/benchmark.py`, `evaluate`, lines 44–51.

Closing infers a pair only when at least two pre-existing endpoints touch the same connected component of newly added pixels. It does not count endpoint-to-interior or interior-to-interior contacts. It can therefore merge unrelated strokes on an intact input while reporting zero predictions and zero pair FP. This differs materially from explicit endpoint-bridge methods and must not be used to claim that closing made no harmful connections.

Confirmed synthetic reproduction using the current four-oriented-kernel closing:

```python
s = np.zeros((64, 64), bool)
s[32, 8:56] = True
s[36:56, 32] = True
out, pairs, ep = infer(s, 'closing', Config(closing_radius=3))
```

Observed result: zero inferred pairs, zero pair FP on intact evaluation, 39 added pixels, and component count decreases from two to one. The added foreground creates an endpoint-to-interior connection that the pair proxy misses. The existing component-count error detects a discrepancy here, but the reported false-bridge rate still incorrectly appears harmless if read as a universal harm metric.

Required fix: retain exact pair metrics for explicit pair methods, label closing's inferred pairs as a restricted proxy, and add universal raster-change metrics for every method: added foreground, false added foreground, changed-image rate on intact inputs, and an explicit new component-contact/merge measure if claiming comparable false-connection rates. Report repair-only pixel precision/recall against the actual removed foreground as well as full-image pixel F1. Alternatively remove closing from the primary pair precision/recall ranking and use common raster/contact metrics for that comparison. A statement that morphology has a different representation is necessary but is not by itself an adequate definition of its unmeasured errors.

The added-component rule also omits paths that alternate added pixels and surviving foreground. Do not describe it as exhaustive endpoint connectivity after closing. Define exactly what the proxy counts and keep that definition stable.

### M3. Promised corruption exclusion accounting is not recorded

Location: `src/benchmark.py`, `corrupt` and `task`, lines 22–42 and 53–67; experiment-plan data section.

The plan explicitly promises to reject and log ambiguous sites and retain accepted/skipped/no-gap information. CSV rows retain only the accepted target count. They do not record eligible-site counts, candidates visited, separation skips, rejection reasons, or which actual targets were accepted. Centers and targets are saved only for selected example images, not every benchmark case. Consequently the declared selection mechanism cannot be audited from the benchmark output, and revised rejection rules in M1 cannot be quantified by category/severity.

Required fix: persist per-image corruption metadata for every source/radius/seed, including accepted centers/target coordinates, eligible-site count, examined candidate count, rejection counts by reason, and whether fewer than the requested maximum of three gaps were obtained. Separate site rejection from zero-gap drawings. Keep zero-gap drawings in the reported population and report results both with their denominator clearly stated and with gap-conditioned recall where appropriate. Save the corruption algorithm/version and relevant constants in run metadata.

## Earlier findings resolved during this review

### R1. Crossing rejection originally missed subpixel crossings — fixed and checked

The first inspected version rejected bridges only when their rasterized pixel sets overlapped. Two bridges `(20,20)–(31,31)` and `(20,31)–(31,20)` were both accepted even though they cross at `(25.5,25.5)`. Four observed components became one because the two disjoint pixel sets are 8-connected.

The implementing agent added continuous segment intersection and 8-neighbor contact with already accepted bridge pixels. The final snapshot accepts only one bridge in the same full-inference reproduction; the result has three components. This resolves the reproduced defect. The new unit test checks the intersection predicate; a full-inference regression matching the reproduction would better protect integration.

### R2. Inference timing charged common features to methods that did not need them — substantially fixed

The initial `task` computed all candidates/tangents/obstacles once and added that time to every method, including no repair and closing. This distorted a runtime comparison. The final version times `infer` independently per method, no repair returns directly, closing does not build the pair-candidate graph, and distance skips tangent estimation. This addresses the principal accounting defect.

Remaining limitations: the candidate loop still rasterizes every candidate and computes the midpoint mask even with `use_obstacles=False` (repair lines 55–56); distance therefore still performs avoidable geometry work. That is real cost of the current implementation, not a timing bookkeeping error, but it is not an optimized distance baseline. Closing's inferred-pair extraction is timed inside `infer` whereas endpoint extraction is native work for the explicit methods; disclose that the timed closing implementation includes this evaluation adapter or separately time raster repair and evaluation adapters. Current measurements run under a multi-process workload, with fixed method order and no dedicated warmup/repetition. Use a serial, warmed, repeated timing pass before making comparative speed claims; report CPU/process/thread settings and medians/distributions.

The timer excludes clean reference rasterization/skeletonization, corruption generation, metric computation, file export, and SVG export. This is appropriate only for the declared **already skeletonized input** setting. Do not call it end-to-end scan vectorization time.

### R3. Matching baseline description and morphology definition — documentation corrected

The initial plan called matching “no abstention” although code applied the absolute score threshold and used `score - threshold` as the matching weight. The final plan now states the same absolute score threshold and no ambiguity-margin abstention. The methods text should also specify the threshold-shifted weights: this is not maximum total raw score and is not maximum-cardinality matching.

The initial read used disk closing; the final implementation unions four oriented line-kernel closings. The plan records this development-stage change. Do not associate the earlier sanity CSV with the new implementation unless rerun, and do not call the current baseline disk closing. Its kernel length is `2*closing_radius+1`; tune its radius on development with a range capable of spanning the target gap severities.

## GT separation and source split

The reviewed benchmark path passes only `observed`, method name, and configuration to `infer`. It does not pass `clean`, target pairs, deletion centers/masks, vector stroke identities, or accepted gap counts. Candidate extraction and endpoint/tangent estimation operate on the observed raster. Clean geometry is used to create benchmark corruption and evaluate results, which is legitimate for this controlled synthetic task. No direct GT leakage was found.

The optional `precomputed` argument could technically contain arbitrary caller-supplied information, but the final benchmark does not use it. This is not evidence of leakage. Preserve the explicit inference boundary as the experiment grows.

The source audit found 80 records in each of the five categories, with 20 development and 60 test IDs per category; all current per-category file hashes match the manifest. No duplicate IDs across the 400 records and no exact cross-split drawing-geometry duplicates were found. All variants of a source are assigned using the source ID before corruption. This supports the intended source-level partition, not a claim about independence of near-duplicate drawings or artist identity.

`load_records` concatenates category files. Thus `--limit 10` selected ten flower drawings only, confirmed by read-only inspection. The sanity run is a smoke check, not a balanced development pilot. Use all development sources or explicit balanced sampling before choosing settings. No development method outcomes were analyzed as part of this review.

A robustness issue in `prepare_data.py`: an existing cache larger than the requested `--per-category` is retained, but the manifest assigns only the first requested records. `load_records` then iterates the entire cached file and indexes missing IDs, potentially raising `KeyError`. This does not affect the current 80-record files. Either write an exact subset or have the loader intentionally select only manifest IDs and verify expected counts/uniqueness/hashes at run start.

## Endpoint evaluation and algorithm interpretation

For explicit endpoint methods, unordered-coordinate set matching computes TP/FP/FN correctly for this exact raster task. Targets are the endpoints induced by deletion, and predictions use the same deterministic endpoint extractor on the final observed raster. The 36-pixel center separation and radii at most six prevent one accepted deletion from invalidating a previous target's local endpoint. Exact matching is reasonable here; it should not be generalized to independently localized endpoints or real images without a tolerance/assignment policy.

The pair metric answers whether the intended two endpoints were connected. It does not establish that the interpolated pixels reproduce the removed curve. A straight chord can be a pair TP and still have poor geometric fidelity. Full-image pixel F1 is dominated by preserved input, making the repair-only metrics requested in M2 useful. `cc_error` is a coarse supplement: a wrong merge and an unrepaired break may cancel in the count.

With strictly positive `cfg.margin`, the conservative margin stage already leaves at most one retained edge incident on any endpoint. If two edges shared an endpoint, each would need to exceed the other's score by the positive margin, which is impossible. The subsequent maximum-weight matching is therefore redundant for that retained graph. The experiment may still compare a useful conservative rule, but must not attribute its result to global conflict resolution or claim that matching improves the proposed positive-margin method. Matching is nontrivial for the baseline and no-margin ablation. Margin zero can retain equal-score competing edges and needs separate interpretation.

The `no_obstacle` ablation removes both the original-foreground obstacle gate and selected-bridge crossing/contact rejection. This agrees with the current plan's combined “obstacle/crossing” wording; it cannot identify each component's separate effect. The distance method's endpoint exclusivity, deterministic score ordering, preservation of original raster pixels, and greedy nearest-distance ranking are consistent with the stated baseline.

## Tests, reproducibility, and launch conditions

Command run: `.venv/Scripts/python.exe -m unittest discover -s tests -v`. The five current tests passed. They cover a straight gap, independent parallel strokes, endpoint exclusivity/input preservation, one TP/FP metric example, and the segment-intersection predicate. Passing them does not cover corruption topology, morphology's missing contact events, full-inference crossing rejection, FN counting, multi-site target persistence, or split/cache validation. Prioritize regression tests for M1 and M2 and a full-path crossing check; there is no need for an expansive implementation-mirroring test suite.

Before the held-out run, record the actual numerical development grids, primary comparison/objective, zero-prediction precision convention, selected per-method settings, and final code/config/manifest hashes. The plan currently says “small fixed grid” without enumerating it. Threshold sweeps may characterize test performance, but cannot select the headline test operating point. Use source-ID paired bootstrap, retaining all radii/seeds of a drawing together, as the plan already requires.

Run metadata currently lacks source-code hashes, the manifest hash, dependency versions, hardware, and rejection metadata. At minimum archive the final code/config/manifest snapshot and runtime environment with every publishable run. Mark the existing sanity run as development-only and tied to its earlier implementation.

After M1–M3 are addressed and development settings are frozen, the narrow controlled-raster experiment is reasonable to run. This review does not establish natural-scan performance, semantic completion, complete vectorization quality, novel global optimization, or external review acceptance. A separate results/aggregation audit remains necessary after the experiments exist.

## Final resolution note — 2026-12-13

The reviewer directly checked the current implementation, without repeating the full review or assessing experimental outcomes. **M3 is resolved:** `corrupt(..., return_audit=True)` returns eligibility, examined-site, accepted-site, and all candidate rejection counters; `task` writes `corruption_audit`, `target_pairs`, and `centers` into every method/case CSV row, independently of example-image selection. Intact controls receive explicit zero-count metadata. Run metadata declares `v2-simple-path-audited` and records SHA256 hashes of `repair.py`, `benchmark.py`, and `prepare_data.py`. This satisfies the outstanding pre-test corruption-accounting condition.

The reviewer also verified that conservative and no-obstacle selection now use the deterministic greedy branch after the margin filter; only the matching baseline and no-margin ablation invoke the global matching solver. For a strictly positive margin, retained edges are already endpoint-disjoint, so this removes a redundant solver without changing those selections. The equivalence statement is limited to strictly positive margin; margin-zero ties require the stated greedy interpretation. The implementing agent reports that all seven tests still pass; this brief follow-up did not rerun the suite, which previously passed independently after the M1/M2 fixes.

**Disposition: all CRITICAL/MAJOR issues identified by this code review are closed for the narrow controlled-raster experiment.** The pre-test code requirements are satisfied based on the actual files inspected. The implementing agent states these changes preceded all held-out runs; this note verifies the implementation state, not the entire execution chronology. Development-selection freezing, honest morphology/timing interpretation, and the separate results/aggregation review remain distinct requirements. This remains same-family provisional review and must not be represented as external cross-model acceptance.

Resolution-snapshot SHA256: `repair.py` = `3d0f88f54461a36424b45f7f3d3664711a4e3e7d37aba71fc456729d9225c8ad`; `benchmark.py` = `ccc3ceca6085f22f8ee55a95ad76ae250c32d14ba014d1c68ad332302562f491`; `prepare_data.py` = `e1348de978260686a7f19d18a1b097ff849492011fab9470db885667b8242bf9`.
