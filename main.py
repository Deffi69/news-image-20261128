#!/usr/bin/env python3
"""Entry point for news-image-20261128.

Copies the pre-rendered front page (entry.png, built by render.py in this
same session) to the output directory. Standard library only, no network,
fully deterministic: the same bytes every run.
"""

import hashlib
import os
import shutil
import sys


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    # verify the copy is byte-identical to the source
    if sha256(src) != sha256(dst):
        print("error: copied entry.png differs from source", file=sys.stderr)
        return 1
    print(f"wrote {dst} ({os.path.getsize(dst)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
