"""Package an immutable Git revision without modifying the research or review records."""

import argparse
import hashlib
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--revision", default="HEAD", help="Git revision to archive")
    args = ap.parse_args()
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", args.revision + "^{commit}"],
        cwd=ROOT,
        text=True,
    ).strip()
    dest = ROOT / "submission" / revision[:8]
    dest.mkdir(parents=True, exist_ok=True)
    source = dest / "ARIS_LineArt_Source.zip"
    paper = dest / "ARIS_LineArt_Experimental_Paper.pdf"
    subprocess.run(
        ["git", "archive", "--format=zip", f"--output={source}", revision],
        cwd=ROOT,
        check=True,
    )
    with zipfile.ZipFile(source) as archive:
        payload = archive.read("paper/main.pdf")
        if archive.testzip() is not None or not payload.startswith(b"%PDF"):
            raise ValueError("Incomplete archive or invalid paper")
        if not paper.exists() or paper.read_bytes() != payload:
            paper.write_bytes(payload)
    hashes = [
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}"
        for path in (paper, source)
    ]
    (dest / "SHA256SUMS.txt").write_bytes(("\n".join(hashes) + "\n").encode())
    print(dest, *hashes, sep="\n")


if __name__ == "__main__":
    main()
