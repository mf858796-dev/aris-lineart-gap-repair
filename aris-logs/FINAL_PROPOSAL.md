# Selective Gap Repair in Raster Line Art

Date: 2026-12-13. Status: frozen before quantitative results.

## Problem anchor
Closing deliberate dropouts can also join legitimately separate strokes. We investigate the precision--coverage tradeoff of conservative raster-only endpoint repair, not a complete photo-to-SVG or modern learned-vectorizer replacement.

## Primary claim to test
Local directional agreement, endpoint exclusivity, and abstention can reduce false bridges relative to unconstrained distance repair. This is a hypothesis, not an established finding. All component ideas have prior art; contribution is their controlled empirical comparison under a disclosed dropout protocol and reproducible SVG export.

## Anti-claim to rule out
An apparent precision gain may result solely from accepting fewer proposals. Include confidence sweeps and matched coverage, plus identical candidate representations for ablations.

## Scope and constraints
Public QuickDraw sketches, fixed source IDs, source-disjoint development and test; synthetic deleted interior segments; intact controls. No user-private textile images will be published. CPU algorithms suffice; no decorative foundation model. Hand-drawn source geometry is used only for rendering and evaluation, never in repair inference.

## Related work boundary
Yin et al., Detecting Viewer-Perceived Intended Vector Sketch Connectivity (TOG/SIGGRAPH 2022), is a close prior and must be cited. Our study neither establishes priority for endpoint connection nor claims superiority over their learned semantic-connectivity system.

## Review
Independent same-family reviewer identified novelty and leakage risks. Reviewer details and full response are retained in REVIEW_01_PROPOSAL.md. A distinct model architecture was not available through the ARIS Codex MCP interface; do not claim cross-model review was performed.
