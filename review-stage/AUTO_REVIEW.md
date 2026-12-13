# Provisional same-family review

# REVIEW 03 — independent results and claim audit

Date: 2026-12-13. Reviewer: a fresh Codex reviewer agent, separate from the implementing agent but from the same model family. Review route: ARIS auto-review-loop results audit.

- `review_independence: same-family`
- `acceptance_status: provisional`
- Coursework experimental completeness score: **8/10**.
- Coursework verdict: **almost**. The completed experimental evidence is adequate for the deliberately narrow coursework claim; final bibliography, compiled-document, and delivery-package verification were still outside this review at handoff.
- CVPR-level novelty/submission score: **3/10; not ready**. This is a transparent empirical study of established ingredients on a restricted synthetic-deletion task, not demonstrated top-venue algorithmic novelty or broad real-world validation.

These are internal reviewer judgments, not a course grade, conference acceptance prediction, external cross-family review, or human peer-review result.

## Latest disposition after implementation follow-up

The implementing agent applied the timing clarification while this raw review was being written. I reread `paper/main.tex`: the methods paragraph now explicitly says closing includes inferred endpoint-pair-proxy extraction, and the geometry-table caption repeats the qualification. Finding 1 below is **resolved**. I also verified that `paper/main.pdf` exists and that the current compile log records nine pages, with no undefined-reference/citation or overfull-box messages found. The implementing agent reports a visual inspection, which I did not independently repeat. The delivery package and clean reproduction instructions remain outside this results audit. The recorded coursework verdict remains **almost**, with no open critical scientific-correctness issue. The original assessment below is retained to show what was checked and corrected during the review.

## Decision and scope

**No CRITICAL correctness or integrity defect was found in the current completed experiment.** The headline aggregation, development selection, source partition, corruption accounting, paired uncertainty calculation, and stated limitations hold up to direct inspection. No new full experiment is required to repair the reported numerical findings. The remaining substantive reporting correction is a small clarification of what the closing runtime includes. Final document/package validation remains necessary before calling the deliverable ready.

I read `paper/main.tex`, its generated tables, `results/summary.json`, `configs/selection.json`, the three held-out run metadata files and raw CSVs, the nine valid development CSVs, the nine operating-point CSVs and summary, `src/analyze.py`, `src/benchmark.py`, `src/repair.py`, `src/run_suite.py`, `src/sweep.py`, `src/qualitative.py`, `src/appendix_tables.py`, `src/prepare_data.py`, the tests, and the proposal/code reviews and experiment plan. I checked the actual artifacts rather than treating the implementing agent's summary as evidence. I did not edit implementation, experimental results, or manuscript files. This report is the only review output written by me.

## Direct verification performed

1. **Complete held-out coverage:** the three headline CSVs contain exactly 27,000 unique `(source ID, radius, seed, method)` rows. They cover all nine methods on 2,700 damaged cases and 300 intact cases per method. There are no duplicate, missing, or unexpected combinations. All 300 test source IDs belong to the test partition, with no overlap with the 100 development IDs.
2. **Count consistency:** every row satisfies `TP + FN = targets` and `TP + FP = predictions`. The added-pixel, off-reference-pixel, and intersection counts satisfy the preservation-based identity used to derive repair-only pixel metrics. Pixel intersection never exceeds either pixel support count.
3. **Identical corruption:** targets, target-coordinate pairs, centers, corruption audits, and reference pixel counts agree across all methods for each of the 3,000 source/radius/seed cases. All 2,700 damaged cases have exactly three target gaps.
4. **Development selection:** I independently recomputed micro-F1 from each of the nine valid development CSVs, verified the expected 100 development IDs and 2,700 rows per configuration, and applied the stable first-best rule. The resulting selection exactly matches `configs/selection.json`. The test execution code reads this selection and does not optimize on test outcomes. Local timestamps place the selection after the completed development grid and before the held-out files. This supports the recorded sequence; local timestamps are not an independent historical attestation of every action.
5. **Run/source consistency:** the existing recorded core-source snapshots in all three held-out metadata files match the current `repair.py`, `benchmark.py`, and `prepare_data.py`. I checked the existing provenance records; no new provenance machinery is proposed.
6. **Aggregation:** recalculating every damaged/intact summary field from the raw rows exactly reproduces `results/summary.json`, within numerical tolerance of 1e-12. The repair-only precision/recall derivation is correct because each inference method preserves the observed foreground, and the corruption only deletes reference foreground.
7. **Uncertainty:** all five 2,000-replicate bootstrap intervals reproduce exactly. Code inspection confirms paired resampling of source IDs with all nine damaged variants retained for each selected source, followed by recomputation of micro-F1 from pooled counts. It does not treat the 2,700 variants or 8,100 gaps as independent original drawings.
8. **Actual inference replay:** I reran 180 method/case rows using one lexicographically selected source from each of the five categories, three radius/seed conditions `(2,0)`, `(4,1)`, `(6,2)`, and intact controls. Every non-runtime field reproduced exactly, including targets, audits, pair counts, and raster metrics. This is a direct execution check, not only a repeat of summary arithmetic.
9. **Operating sweep:** all 8,100 sweep rows have the expected source/method coverage, and the reported TP/FP/FN points reproduce from those rows. The interpolated 80% recall precisions are 96.4658% for tangent/mutual and 97.0828% for CER. They are interpolation results, appropriately described as descriptive rather than an observed new operating point or a significance test.
10. **Regression suite:** `.venv/Scripts/python.exe -m unittest discover -s tests -v` passes all seven tests. They include the deleted-cycle and intact-morphology regressions. This remains a targeted suite, not a proof of correctness on every possible raster.

## Headline evidence and supported interpretation

The raw damaged-case totals are:

| Method | TP | FP | FN | Pair F1 (%) |
|---|---:|---:|---:|---:|
| No repair | 0 | 0 | 8,100 | 0.0000 |
| Oriented closing, restricted pair proxy | 2,213 | 13,788 | 5,887 | 18.3644 |
| Distance greedy | 7,735 | 5,176 | 365 | 73.6281 |
| Tangent greedy | 7,551 | 666 | 549 | 92.5538 |
| Global matching | 7,551 | 666 | 549 | 92.5538 |
| Mutual best | 7,551 | 666 | 549 | 92.5538 |
| CER | 7,783 | 722 | 317 | 93.7428 |
| CER without margin | 7,783 | 760 | 317 | 93.5288 |
| CER without obstacle/contact safeguards | 7,781 | 902 | 319 | 92.7248 |

CER's 1.1891 percentage-point F1 improvement over tangent has a source-bootstrap 95% interval of [0.5131, 1.8591] percentage points. However, CER has lower precision (91.5109% versus 91.8949%) and more damaged-case false pairs (722 versus 666). Its advantage comes from higher recall (96.0864% versus 93.2222%). The manuscript now reports this directly. Calling it uniform precision dominance would be incorrect, but the current qualified F1 claim is supported.

The methods are independently development-tuned: CER uses distance 18 and threshold 0.05, while tangent uses distance 14 and threshold 0.25. The headline gain cannot isolate the causal contribution of one filter. The paper correctly acknowledges this and explains that the larger-radius benefit partly reflects the candidate-distance range. The common-geometry threshold sweep and common-configuration ablations supply complementary evidence without changing the headline selection.

The intact-image change rates are exactly 60/300 for CER, 63/300 for tangent, 229/300 for distance, and 77/300 for the no-obstacle/contact ablation. CER nevertheless predicts 80 false pairs on intact inputs versus tangent's 74. The existing manuscript does not claim CER dominates all intact harm measures. Its 20% intact-edit limitation is prominent and should remain so.

CER's repair-only pixel precision is 64.5165%, with removed-pixel recall 66.2789%. This supports the manuscript's distinction between endpoint correctness and curve fidelity. Full-image pixel overlap alone would obscure the weak geometry recovery because unchanged foreground dominates the score.

## Prior concerns checked, with disposition

### Corruption integrity and accounting: resolved for the inspected run

The generator requires a single connected removed path, degree-two foreground in the current observed raster, no internal branch, and exactly two removed-path ends, followed by the local endpoint checks. Its eligibility and acceptance do not inspect predictor scores or outcomes. The inference path receives only the observed raster, method name, and configuration. No ground-truth leakage was found.

The accumulated audit is 8,100 accepted sites from 9,409 examined sites: 1,247 separation skips, 60 disconnected removals, and two non-simple-path removals. Other logged rejection categories are zero. Eligible sites total 1,712,157 across repeated cases. The per-case accounting identities hold, and all targets/centers are retained. The previous review's M3 is therefore resolved for the current run. Eligibility still intentionally excludes difficult junction neighborhoods; that is a disclosed scope restriction rather than evidence of natural-gap performance.

### Morphology comparability: adequately qualified, with one timing clarification outstanding

Closing's inferred pair set can miss endpoint-to-interior or other contacts. The paper now labels its pair score as a restricted proxy, provides common raster-change/geometry metrics, and explicitly rejects equating pair FP with every harmful edit. This addresses the earlier scientific-comparability concern. Closing is not evidence of exhaustive state-of-the-art baseline coverage, and the manuscript does not present it that way.

### Positive-margin matching and ablations: supported on this benchmark

The positive-margin argument is correct: two surviving candidates cannot share an endpoint when the margin is strictly positive. CER therefore does not need a global endpoint matching solver after that filter. The paper presents the fact as elementary and does not claim a new matching algorithm.

I specifically investigated a possible ablation confound: the no-margin implementation uses maximum-weight matching whereas CER uses deterministic greedy selection after its margin gate. In a read-only execution diagnostic, I substituted deterministic greedy endpoint selection for matching in memory and compared the final accepted pair sets, including the downstream obstacle/contact rejection. Across **all 3,000 test cases, zero pair sets differed**. Thus that selector difference does not explain the observed no-margin result in this experiment. This equality must not be generalized to arbitrary candidate graphs.

The no-margin change removes 38 damaged-case false pairs without changing pooled TP or FN. Its F1 interval [0.0113, 0.4900] percentage points is small and close to zero at the lower endpoint. The paper calls the effect small; it should continue to avoid describing it as a robust general discovery or using the multiple secondary contrasts as confirmatory tests.

The no-obstacle ablation removes both existing-foreground rejection and selected-bridge crossing/contact safeguards. The manuscript states this combined scope and does not claim to separate the individual contributions.

Although `configs/selection.json` includes independently optimized development entries for `no_margin` and `no_obstacle`, `run_suite.py` explicitly skips those entries for held-out dispatch and attaches both ablations to the CER configuration. `test_group1.json` confirms distance 18/threshold 0.05 for both. There is no actual held-out configuration error.

## Remaining weaknesses and minimum fixes, ranked

1. **Minor but concrete timing-definition omission.** The statement that runtime excludes metrics needs a qualification for closing. Its timed `infer()` branch labels connected added-pixel components, dilates each component, locates adjacent observed endpoints, and enumerates inferred pairs. That is the pair-evaluation adapter as well as the morphological operation. **Minimum fix:** add a sentence near the timing definition/table that closing time includes inferred-pair-proxy extraction and is not pure morphological-operation latency. No rerun is needed unless the paper wishes to compare pure raster-repair speed. The restricted CER-versus-tangent timing statement is unaffected.
2. **Final deliverable not yet audited.** This review did not validate a completed PDF, resolved references, figure/table legibility, or a clean documented reproduction/package. The manuscript was still receiving its bibliography and first compile during the review. **Minimum fix:** finish the compilation and inspect the actual delivered PDF and runnable instructions. This is a delivery gate, not a claim that the experimental numbers are invalid.
3. **Low-priority artifact-label ambiguity.** The unused development-optimum ablation entries in `selection.json` can confuse someone who inspects that file without the runner. **Minimum fix:** a short reproduction note stating that these entries record exploratory development optima, while both held-out ablations inherit CER's configuration as recorded in `test_group1.json`. Do not silently rewrite historical numeric records merely to hide the distinction.
4. **Scientific breadth and novelty remain limited.** There is no real-gap annotated evaluation, independent curve-generator stress test, broad density/curvature/junction stratification, or reproduced learned connectivity baseline. Those were ambitions in the proposal review, not evidence produced by the current experiment. **Minimum coursework fix:** retain the narrow claims and explicit omissions already present. **Minimum fix for a credible top-venue claim:** substantial new evidence and a demonstrated novel contribution; polishing these tables alone cannot establish either. This is not a request to fabricate unavailable results or extend the current coursework task indefinitely.

## Corrections observed during review

The initial manuscript read contained severity values 94.08%/93.81%, a 64.53% repair-pixel precision, and an exact curve-overlap statement. A subsequent direct read confirms that the implementing agent corrected these to 94.11%/93.77%/93.35%, 64.52%, and “nearly overlap and are identical from threshold 0.3 upward.” The low-threshold tangent/mutual counts differ by two false pairs at thresholds 0, 0.1, and 0.2. These are resolved textual issues, not open numerical defects in the result artifacts.

## Memory update

- Previous M1 corruption defect: fixed in the inspected source; current targets, audits, regression, and sampled inference replay support the corrected run.
- Previous M2 morphology comparability: resolved by restricted-proxy language and universal raster metrics. Closing's timed proxy extraction still needs an explicit sentence.
- Previous M3 corruption accounting: resolved; full per-case audit and target coordinates are present and consistent.
- Development/test leakage suspicion: no leakage found. The development optimum is reproducible; actual test ablations inherit CER settings. Distinguish the unused development-ablation optima from held-out dispatch in documentation.
- Aggregation and clustered-bootstrap suspicion: no defect found; raw counts, summary fields, and all intervals reproduce.
- No-margin solver-switch suspicion: tested across all 3,000 cases; zero accepted-pair differences, so no measured confound here.
- Claims are appropriately modest: independently tuned F1 improves, precision does not dominate, intact harm persists, repair geometry is weak, and no natural-scan or general-vectorization result is established.
- Coursework evidence is strong enough for the restricted study; overall verdict remains **almost** until the small timing disclosure and final compiled/package verification are complete. Same-family assessment remains provisional.
- Follow-up: the timing disclosure is now directly verified as corrected. A nine-page compiled artifact and clean reference/overfull log check are directly verified; visual inspection is reported by the implementing agent, and final delivery/package verification remains with that agent.
