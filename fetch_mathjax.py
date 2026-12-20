"""Download a local copy of MathJax into static/mathjax, so worksheets that use
math work offline. Uses only the Python standard library (no Node or npm).

    python fetch_mathjax.py

The version comes from MATHJAX_VERSION in core.py. Until a local copy exists,
worksheets load MathJax from a CDN instead.
"""
import io
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

from core import MATHJAX_VERSION

URL = f"https://registry.npmjs.org/mathjax/-/mathjax-{MATHJAX_VERSION}.tgz"
DEST = Path(__file__).parent / "static" / "mathjax"


def main():
    if (DEST / "tex-svg.js").exists():
        print(f"MathJax is already installed in {DEST}")
        return 0

    print(f"Downloading MathJax {MATHJAX_VERSION}...")
    try:
        with urllib.request.urlopen(URL, timeout=60) as resp:
            data = resp.read()
    except OSError as exc:
        print(f"Download failed: {exc}")
        return 1

    # Unpack into a temporary folder first, so a failed run never leaves a
    # half-installed copy behind.
    tmp = DEST.with_name("mathjax.partial")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    root = tmp.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar.getmembers():
            if not (member.isfile() or member.isdir()):
                continue
            # npm tarballs keep everything under a top-level "package/" folder.
            name = member.name.split("/", 1)[1] if "/" in member.name else ""
            if not name:
                continue
            target = (root / name).resolve()
            if root not in target.parents and target != root:
                continue  # never write outside the destination folder
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out)

    if not (tmp / "tex-svg.js").exists():
        print("The download did not contain tex-svg.js, so the CDN will be used instead.")
        shutil.rmtree(tmp, ignore_errors=True)
        return 1

    shutil.rmtree(DEST, ignore_errors=True)
    tmp.rename(DEST)
    print(f"Installed MathJax {MATHJAX_VERSION} in {DEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
