# Revision record

The first release is preserved at Git revision 2bf155f. The three original same-family reviews and the archived scores describe that release only. No new reviewer score was assigned for the extension.

The [follow-up plan](EXTENSION_PLAN.md) was written after the initial results but before computing new outcomes. Calibration and evaluation were separated by source ID. The Feather archive contained 287 individual icons plus one duplicate sprite, which was excluded from the source count. Two three-dot icons supplied no eligible paths. All intact icons were retained.

The primary comparison is the F1 difference between image and pair gating at a nominal 5% level with three deleted spans in new QuickDraw drawings. One-gap and transfer comparisons, secondary levels, and a tangent baseline at common geometry complement this estimate. Conditional intervals use 2,000 paired draws by source ID with a fixed cutoff.

After looking at these comparisons we added the contrast between gap counts, a check for false pairs already predicted on intact drawings, the example crops, a joint bootstrap over calibration and test pools, and SVG readback. The joint bootstrap resamples the two pools independently and shares each test draw across both conditions and policies. Its empirical reversal frequency is descriptive.

The initial protocol was rerun after spatial indexing, local contact lookup, margin optimization, and portable LF data hashes. All initial CSV fields matched the prior release except timing and the no-repair endpoint diagnostic, which now counts the actual endpoints. See [REPLAY.json](REPLAY.json). Updated SVG export preserves isolated pixels and locates vertices at pixel centers. The user-facing exporter additionally merges constant-direction runs.

The study remains limited to synthetic paths removed after skeletonization. The runtime measurements are concurrent CPU observations. No learned comparator or annotation of natural breaks was used.

New bibliography checks used the original publications and Crossref metadata for [directional gap closing](https://doi.org/10.1109/ICSINTESA68165.2025.11413787), [the sketch processing survey](https://doi.org/10.1111/cgf.70079) and [conformal outlier tests](https://doi.org/10.1214/22-AOS2244). The repository and archive are identified separately for [Feather](https://github.com/feathericons/feather) and [ARIS](../third_party/ARIS_PROVENANCE.json).
