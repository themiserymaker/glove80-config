#!/usr/bin/env python3
"""Render a Layout Editor .json into a .keymap without the editor.

The editor's output is mostly fixed text (helper macros, system behaviors,
key positions) around four parts that come from the layout: the layer-name
defines, Custom Device-tree, Custom Defined Behaviors and the keymap itself.
So a previous editor export serves as the template: those four parts are
swapped for the new layout's, the rest is kept byte for byte.

  editor_compile.py NEW.json TEMPLATE.json TEMPLATE.keymap > NEW.keymap

TEMPLATE.json/.keymap must be one export pair (the same layout), so its
custom text can be located in its keymap. --check renders TEMPLATE.json
itself and exits non-zero unless the result equals TEMPLATE.keymap.

Limits: the layout's own macros, hold-taps, combos and input listeners must
be empty (Glorious Engrammer defines all of those in its custom text).
"""

import argparse
import json
import re
import sys
from pathlib import Path

DEFINES_START = "/* Automatically generated layer name defines */\n"
DEFINES_END = "\n/* To deal with the situation where there is no Lower layer"
KEYMAP_START = "/* Automatically generated keymap */\n"

# Behaviours the editor spells differently in the keymap than in its JSON.
RENAMED = {"&reset": "&sys_reset"}
# Layer behaviours whose numeric parameter the editor writes as LAYER_<name>.
LAYER_BY_NAME = {"&tog", "&mo"}


def param(p, names, by_name):
    """One binding parameter, with nested parameters as Fn(a,b)."""
    value = p["value"]
    if isinstance(value, int) and by_name:
        return f"LAYER_{names[value]}"
    inner = p.get("params") or []
    if inner:
        return f"{value}({','.join(param(q, names, False) for q in inner)})"
    return str(value)


def binding(key, names):
    """One key's binding as the editor writes it."""
    value = key["value"]
    params = key.get("params") or []
    if value == "Custom":
        return params[0]["value"]
    if value == "&magic":
        return "&magic LAYER_Magic 0"
    value = RENAMED.get(value, value)
    by_name = value in LAYER_BY_NAME
    return " ".join([value] + [param(p, names, by_name) for p in params])


def keymap_block(layout):
    names = layout["layer_names"]
    out = ["/ {", "    keymap {", '        compatible = "zmk,keymap";', "", ""]
    for name, keys in zip(names, layout["layers"]):
        out.append(f"        layer_{name} {{")
        out.append("            bindings = <")
        out.append("  ".join(binding(k, names) for k in keys))
        out.append("            >;")
        out.append("        };")
        out.append("")
    out += ["    };", "};", ""]
    return "\n".join(out)


def defines_block(layout):
    return "".join(f"#define LAYER_{n} {i}\n" for i, n in enumerate(layout["layer_names"]))


def swap_once(text, old, new, what):
    if text.count(old) != 1:
        sys.exit(f"template: {what} found {text.count(old)} times, expected once")
    return text.replace(old, new)


def render(layout, template_layout, template_keymap):
    for part in ("macros", "holdTaps", "combos", "inputListeners"):
        if layout.get(part):
            sys.exit(f"layout has {part}; only custom-text layouts are supported")

    text = template_keymap
    a = text.index(DEFINES_START) + len(DEFINES_START)
    b = text.index(DEFINES_END, a)
    text = text[:a] + defines_block(layout) + text[b:]

    for part in ("custom_devicetree", "custom_defined_behaviors"):
        old, new = template_layout[part], layout[part]
        if old:
            text = swap_once(text, old, new, part)
        elif new:
            sys.exit(f"template has no {part} to replace")

    return text[: text.index(KEYMAP_START) + len(KEYMAP_START)] + keymap_block(layout)


def normalized(text):
    """Whitespace-insensitive form, for comparing against the editor's output."""
    return re.sub(r"\s+", " ", text).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("layout", type=Path, nargs="?")
    ap.add_argument("template_json", type=Path)
    ap.add_argument("template_keymap", type=Path)
    ap.add_argument("--check", action="store_true", help="render the template and compare")
    args = ap.parse_args()

    template_layout = json.loads(args.template_json.read_text())
    template_keymap = args.template_keymap.read_text()

    if args.check:
        got = render(template_layout, template_layout, template_keymap)
        same = normalized(got) == normalized(template_keymap)
        print("check: identical to the editor's keymap" if same else "check: DIFFERS")
        sys.exit(0 if same else 1)

    layout = json.loads(args.layout.read_text())
    sys.stdout.write(render(layout, template_layout, template_keymap))


if __name__ == "__main__":
    main()
