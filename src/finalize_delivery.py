"""Record review provenance and assemble local delivery artifacts."""
from pathlib import Path
import datetime
import html
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
review = ROOT / 'review-stage'
raw = (review / 'REVIEW_03_RESULTS.md').read_text(encoding='utf8')
state = {
    'run_id': 'run_20261213_lineart_v2', 'round': 1,
    'status': 'completed', 'review_independence': 'same-family',
    'acceptance_status': 'provisional',
    'coursework_assessment': {'score': 8, 'verdict': 'almost'},
    'cvpr_novelty_assessment': {'score': 3, 'verdict': 'not ready'},
    'scope': 'Internal provisional review, not an official course grade or venue decision.',
    'pending_experiments': [],
    'package_validation': 'See results/package_validation.json for final delivery checks.'
}
(review / 'REVIEW_STATE.json').write_text(json.dumps(state, indent=2), encoding='utf8')
(review / 'AUTO_REVIEW.md').write_text('# Provisional same-family review\n\n' + raw, encoding='utf8')
(review / 'AUTO_REVIEW.html').write_text('<!doctype html><meta charset="utf-8"><title>Provisional research review</title><pre style="white-space:pre-wrap">' + html.escape(raw) + '</pre>', encoding='utf8')
(review / 'REVIEWER_MEMORY.md').write_text('Closed: corruption of unrelated cycles; continuous bridge crossings; corruption accounting; metric comparability; timing disclosure.\nRetained limitations: synthetic deletions, modest novelty, intact-image harm, weak geometric fidelity, no learned baseline or natural-gap evaluation.\nReview remains same-family and provisional.\n', encoding='utf8')
trace = {'review': 'review-stage/REVIEW_03_RESULTS.md', 'backend': 'codex', 'requested_model': 'gpt-6-astra', 'requested_reasoning_effort': 'xhigh', 'reported_model_identity': None, **state}
(ROOT / '.aris/traces/results_review.json').write_text(json.dumps(trace, indent=2), encoding='utf8')
receipt = review / 'ACQUITTAL_LOG.jsonl'
if not receipt.exists():
    receipt.write_text(json.dumps({'timestamp': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'trace_id': 'results_review', **state}) + '\n', encoding='utf8')
delivery = ROOT / 'submission'
delivery.mkdir(exist_ok=True)
shutil.copy2(ROOT / 'paper/main.pdf', delivery / 'ARIS_LineArt_Experimental_Paper.pdf')
print('Review provenance and PDF delivery assembled.')
