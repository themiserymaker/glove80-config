#!/usr/bin/env python3
"""Find layer references a Layout Editor .json leaves dangling.

Removing a layer in the editor deletes its `#define LAYER_<name>`; code in
Custom Defined Behaviors that names it outside an `#ifdef LAYER_<name>`
guard then fails the firmware build. This runs the C preprocessor over the
custom text with exactly the layout's layers defined (as the editor does)
and reports what is left over, plus keys that name a missing layer.

  check_layers.py LAYOUT.json               # problems in this layout
  check_layers.py LAYOUT.json --what-if     # per layer: what removing it breaks
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LAYER_BEHAVIOURS = {"&tog", "&mo", "&to", "&sl", "&lt"}


def custom_text(layout):
    return layout["custom_devicetree"] + "\n" + layout["custom_defined_behaviors"]


def preprocess(text, layers, stub_dir):
    """The custom text after cpp, with only `layers` defined."""
    defines = "".join(f"#define LAYER_{n} {i}\n" for i, n in enumerate(layers))
    # assembler-with-cpp, as Zephyr does: devicetree has `#binding-cells`.
    cmd = ["cpp", "-x", "assembler-with-cpp", "-P", "-nostdinc", "-undef", "-w", "-I", stub_dir]
    run = subprocess.run(cmd, input=defines + text, capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"cpp failed:\n{run.stderr[:800]}")
    return run.stdout


def stub_includes(text):
    """Empty stand-ins for the custom text's #includes; only LAYER_ matters here."""
    stub = tempfile.mkdtemp(prefix="check_layers.")
    for inc in set(re.findall(r"#include\s*<([^>]+)>", text)):
        path = os.path.join(stub, inc)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").close()
    return stub


def dangling_in_code(layout, layers, stub):
    out = preprocess(custom_text(layout), layers, stub)
    return sorted(set(re.findall(r"\bLAYER_\w+", out)))


def dangling_in_keys(layout, layers):
    """(layer, key index, binding) for keys naming a layer not in `layers`."""
    names = layout["layer_names"]
    found = []
    for name, keys in zip(names, layout["layers"]):
        if name not in layers:
            continue
        for i, key in enumerate(keys):
            text = json.dumps(key)
            for ref in re.findall(r"\bLAYER_(\w+)", text):
                if ref not in layers:
                    found.append((name, i, f"LAYER_{ref}"))
            # The editor writes &magic as `&magic LAYER_Magic 0`.
            if key.get("value") == "&magic" and "Magic" not in layers:
                found.append((name, i, "&magic without a Magic layer"))
            if key.get("value") in LAYER_BEHAVIOURS:
                for p in key.get("params") or []:
                    v = p.get("value")
                    if isinstance(v, int) and (v >= len(names) or names[v] not in layers):
                        found.append((name, i, f"{key['value']} {v}"))
                if not key.get("params"):
                    found.append((name, i, f"{key['value']} without a layer"))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("layout", type=Path)
    ap.add_argument("--what-if", action="store_true", help="report, per layer, what removing it breaks")
    args = ap.parse_args()

    layout = json.loads(args.layout.read_text())
    names = layout["layer_names"]
    stub = stub_includes(custom_text(layout))

    if args.what_if:
        for name in names:
            rest = [n for n in names if n != name]
            code = [r for r in dangling_in_code(layout, rest, stub) if r == f"LAYER_{name}"]
            keys = sorted({k[0] for k in dangling_in_keys(layout, rest)})
            print(f"{name:12} code: {'breaks' if code else 'ok':6} keys in: {', '.join(keys) or '-'}")
        return

    code = dangling_in_code(layout, names, stub)
    keys = dangling_in_keys(layout, names)
    for ref in code:
        print(f"code: {ref} is used outside an #ifdef guard but not defined")
    for layer, i, what in keys:
        print(f"key: {layer}[{i}] {what}")
    print("ok" if not code and not keys else f"{len(code) + len(keys)} problem(s)")
    sys.exit(1 if code or keys else 0)


if __name__ == "__main__":
    main()
