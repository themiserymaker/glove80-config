#!/usr/bin/env python3
"""Bring Engrammer's derived parts back in line with the base layer.

Run on any editor export after moving keys on the base layer: rewrites the
KEY_/LAY_ table and the home row helper layers, and puts the fingerprint
on exactly the keys that reach each layer.

    relink.py export.json [out.json]   (default: in place)
"""
import json
import sys

from restart_draft import mark_holds, regenerate_base_table


def relink(d, base="Dvorak"):
    names = d["layer_names"]
    layers = dict(zip(names, d["layers"]))
    regenerate_base_table(d, layers, base)
    mark_holds(layers, names, base)
    d["layers"] = [layers[n] for n in names]
    return d


if __name__ == "__main__":
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else src
    d = relink(json.load(open(src)))
    json.dump(d, open(dst, "w"), indent=2)
