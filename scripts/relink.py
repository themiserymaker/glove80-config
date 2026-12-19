#!/usr/bin/env python3
"""Bring Engrammer's derived parts back in line with the base layer.

Run on any editor export after moving keys on the base layer: rewrites the
KEY_/LAY_ table and the home row helper layers, and puts the fingerprint
on exactly the keys that reach each layer.

    relink.py [export.json [out.json]]   (default: newest in in/, in place)
"""
import json
import sys
from pathlib import Path

from restart_draft import mark_holds, regenerate_base_table


def relink(d, base="Dvorak"):
    names = d["layer_names"]
    layers = dict(zip(names, d["layers"]))
    regenerate_base_table(d, layers, base)
    mark_holds(layers, names, base)
    d["layers"] = [layers[n] for n in names]
    return d


if __name__ == "__main__":
    inbox = Path(__file__).resolve().parent.parent / "in"
    exports = sorted(inbox.glob("*.json"), key=lambda p: p.stat().st_mtime)
    if len(sys.argv) < 2 and not exports:
        sys.exit(f"no .json export in {inbox}")
    src = sys.argv[1] if len(sys.argv) > 1 else str(exports[-1])
    dst = sys.argv[2] if len(sys.argv) > 2 else src
    d = relink(json.load(open(src)))
    json.dump(d, open(dst, "w"), indent=2)
    print(f"relinked: {dst}")
