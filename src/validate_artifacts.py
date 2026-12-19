"""Verify source checksums, counts, policy decisions, tables and optional TeX log."""

import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from itertools import product

from analyze import ORDER, read_rows, summary
from analyze_extension import LABELS, read, summarize
from benchmark import ROOT, load_records
from extension import OUT
from gating import cutoff
from prepare_extension import extension_records, icons
from run_suite import scores


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_original():
    dev = {r["key_id"] for r in load_records("dev")}
    test = {r["key_id"] for r in load_records("test")}
    assert len(dev) == 100 and len(test) == 300 and not dev & test
    grid = json.loads((ROOT / "results/development_grid.json").read_text())
    selection = json.loads((ROOT / "configs/selection.json").read_text())
    assert len(grid) == 9
    for row in grid:
        assert (
            scores(ROOT / "results" / ("dev_" + row["config"].replace(".json", ".csv")))
            == row["scores"]
        )
    for method, record in selection.items():
        best = max(grid, key=lambda r: r["scores"][method])
        assert "configs/" + best["config"] == record["config"]
    for pattern in ("test_group*.csv", "dev_d*.csv", "sweep_*.csv"):
        files = list((ROOT / "results").glob(pattern))
        assert len(files) == (3 if pattern.startswith("test") else 9)
        for path in files:
            meta = json.loads(path.with_suffix(".json").read_text())
            assert meta["protocol"] == "v2-simple-path-audited"
            for name, h in meta["source_hashes"].items():
                assert digest(ROOT / "src" / name) == h, name
            if pattern.startswith("test"):
                for m in meta["methods"]:
                    cfg = selection["conservative" if m.startswith("no_") else m]["config"]
                    assert json.loads((ROOT / cfg).read_text()) == meta["config"]
    rows = read_rows()
    expected = set(product(test, [2, 4, 6], [0, 1, 2], ORDER)) | set(
        product(test, [0], [0], ORDER)
    )
    assert len(rows) == len(expected) == 27000
    cases = {}
    for r in rows:
        idx = (r["key_id"], r["radius"], r["seed"])
        expected.remove((*idx, r["method"]))
        case = (r["target_pairs"], r["centers"], r["corruption_audit"])
        assert cases.setdefault(idx, case) == case
        audit = json.loads(r["corruption_audit"])
        assert len(json.loads(r["target_pairs"])) == r["targets"] == audit["accepted_sites"]
        assert r["tp"] + r["fn"] == r["targets"] == (3 if r["radius"] else 0)
        assert r["tp"] + r["fp"] == r["predictions"]
        assert audit["examined_sites"] == sum(
            v for k, v in audit.items() if k not in ("examined_sites", "eligible_sites")
        )
    stats = json.loads((ROOT / "results/summary.json").read_text())
    for m in ORDER:
        for flag, group in ((True, "damaged"), (False, "intact")):
            assert stats[group][m] == summary(
                [r for r in rows if r["method"] == m and bool(r["radius"]) == flag]
            )
    assert stats["corruption_totals"]["accepted_sites"] == 8100
    return len(rows)


def check_followup():
    calibration, test = extension_records()
    sources = {r["key_id"] for r in test}
    shapes = {"icon-" + name for name, _ in icons()}
    assert len(shapes) == 287 and len(sources) == 300
    meta = json.loads((OUT / "protocol.json").read_text())
    for file, h in meta["sha256"].items():
        assert digest(ROOT / file) == h, file
    cal = json.loads((OUT / "calibration.json").read_text())
    assert set(cal["calibration_maxima"]) == {r["key_id"] for r in calibration}
    for level, v in cal["levels_percent"].items():
        assert v == cutoff(list(cal["calibration_maxima"].values()), int(level) / 100)
    excluded = {(r["key_id"], r["radius"]) for r in meta["excluded_source_radii"]}
    assert len(excluded) == 6
    cases = defaultdict(dict)
    rows = list(read())
    for r in rows:
        key = r["key_id"]
        assert key in (sources if r["domain"] == "QuickDraw" else shapes)
        idx = (key, r["radius"], r["gaps"])
        assert r["method"] not in cases[idx]
        cases[idx][r["method"]] = r
        pred = r["predictions"]
        assert len(pred) == len(r["scores"]) == r["tp"] + r["fp"]
        assert r["tp"] == sum(p in r["targets"] for p in pred)
        assert r["tp"] + r["fn"] == len(r["targets"]) == r["gaps"]
        assert r["changed"] == int(r["added"] > 0)
    expected = {(key, 0, 0) for key in sources | shapes}
    expected.update(
        (key, r, n)
        for key, r, n in product(sources | shapes, (2, 4, 6), (1, 3))
        if (key, r) not in excluded
    )
    assert set(cases) == expected
    for (key, radius, n), group in cases.items():
        assert set(group) == set(LABELS)
        cer = group["cer"]
        assert all(
            r["targets"] == cer["targets"] and r["centers"] == cer["centers"]
            for r in group.values()
        )
        if n == 1:
            assert cer["targets"] == cases[key, radius, 3]["cer"]["targets"][:1]
        for level, value in cal["levels_percent"].items():
            pair = group["pair" + level]
            image = group["image" + level]
            keep = [
                p
                for p, s in zip(cer["predictions"], cer["scores"], strict=True)
                if s > value
            ]
            assert pair["predictions"] == keep
            assert image["predictions"] == (cer["predictions"] if keep else [])
            assert pair["changed"] == image["changed"]
    assert summarize(rows) == json.loads((OUT / "summary.json").read_text())
    audit = json.loads((OUT / "svg_audit.json").read_text())
    with (OUT / "svg_audit.csv").open() as f:
        svg = list(csv.DictReader(f))
    assert len(svg) == 585 and {r["key_id"] for r in svg} == {
        k for k, rad, n in cases if rad == 4 and n == 3
    }
    for domain, s in audit.items():
        subset = [r for r in svg if r["domain"] == domain]
        assert len(subset) == s["n"]
        for k in (
            "vertices_before",
            "vertices_after",
            "intersection",
            "predicted",
            "reference",
            "disagreement",
        ):
            assert sum(int(r[k]) for r in subset) == s[k]
        assert (
            s["disagreement"] == 0 and s["intersection"] == s["predicted"] == s["reference"]
        )
    with (OUT / "sensitivity.csv").open() as f:
        draws = list(csv.DictReader(f))
    info = json.loads((OUT / "sensitivity.json").read_text())
    assert len(draws) == info["draws"] == 2000
    assert info["reversal_count"] == sum(
        float(r["one_gap_pp"]) < 0 < float(r["three_gaps_pp"]) for r in draws
    )
    return len(rows)


def check_paper(require_log):
    paper = ROOT / "paper"
    tex = (paper / "main.tex").read_text(encoding="utf8")
    bib = (paper / "references.bib").read_text(encoding="utf8")
    cited = {k for group in re.findall(r"\\cite\{([^}]+)\}", tex) for k in group.split(",")}
    assert cited <= set(re.findall(r"@\w+\{([^,]+),", bib))
    for table in re.findall(r"\\input\{([^}]+)\}", tex):
        assert (paper / f"{table}.tex").is_file()
    for file in re.findall(r"\\includegraphics\[[^]]+\]\{([^}]+)\}", tex):
        assert (ROOT / "figures" / file).is_file()
    if require_log:
        log = (paper / "main.log").read_text(encoding="utf8")
        assert not re.search(
            r"Overfull|Citation .*undefined|Reference .*undefined|undefined references|multiply defined",
            log,
        )
    return len(cited)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run validation without Python -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tex-log",
        action="store_true",
        help="Also require a clean paper/main.log from the local build",
    )
    args = parser.parse_args()
    result = dict(
        status="passed",
        original_test_rows=check_original(),
        followup_rows=check_followup(),
        cited_references=check_paper(args.tex_log),
        tex_log_checked=args.tex_log,
        svg_cases=585,
    )
    print(json.dumps(result, indent=2))
