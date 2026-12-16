#!/usr/bin/env python3
"""Restart draft: turn an editor export into the slimmed-down Dvorak layout.

Removes unused layers (remapping numeric layer references), rewrites the
Dvorak base and adds Digits; Symbol stays as Engrammer ships it.
"""
import copy
import json
import re
import sys
import uuid

REMOVE = ["Enthium", "Typing", "Gaming", "Mouse", "Mouse_slow", "Mouse_fast",
          "Mouse_warp", "Emoji", "Factory", "Lower", "World"]
LAYER_REF = {"&to", "&tog", "&mo", "&sl"}

# Left key -> mirrored right key (same finger), per Glove80 row.
def mirror(i):
    for lo, hi, s in ((0, 9, 9), (10, 21, 31), (22, 33, 55), (34, 45, 79), (46, 63, 109), (64, 79, 143)):
        if lo <= i <= hi:
            return s - i

NONE = {"value": "&none"}
TRANS = {"value": "&trans"}
def kp(code, **deco):
    k = {"value": "&kp", "params": [{"value": code}]}
    if deco:
        k["decoration"] = deco
    return k
def custom(raw, **deco):
    k = {"value": "Custom", "params": [{"value": raw}]}
    if deco:
        k["decoration"] = deco
    return k
THUMB = "#d1c4e9ff"


# Engrammer's per-position names, in key position order 0..79.
def _row(side, cols, row):
    return [f"{side}_C{c}R{row}" for c in cols]
POS_NAMES = (
    _row("LH", range(6, 1, -1), 1) + _row("RH", range(2, 7), 1)
    + _row("LH", range(6, 0, -1), 2) + _row("RH", range(1, 7), 2)
    + _row("LH", range(6, 0, -1), 3) + _row("RH", range(1, 7), 3)
    + _row("LH", range(6, 0, -1), 4) + _row("RH", range(1, 7), 4)
    + _row("LH", range(6, 0, -1), 5) + ["LH_T1", "LH_T2", "LH_T3", "RH_T3", "RH_T2", "RH_T1"] + _row("RH", range(1, 7), 5)
    + _row("LH", range(6, 1, -1), 6) + ["LH_T4", "LH_T5", "LH_T6", "RH_T6", "RH_T5", "RH_T4"] + _row("RH", range(2, 7), 6)
)
assert len(POS_NAMES) == 80

HOLD_LAYER = re.compile(r"^&(?:thumb|space|stumb|crumb|mo)\s+(LAYER_\w+)\s*(\w+)?$")
TAP_FORMS = [
    (re.compile(r"^&\w+\s*\((\w+),"), 1),          # &LeftPinky (A, LAYER_Dvorak)
    (re.compile(r"^&sticky_key_modtap\s+\w+\s+(\w+)$"), 1),
]


def tap_and_layer(key):
    """(tap keycode, hold layer) of a base layer key, as Engrammer's table wants."""
    v = key["value"]
    if v == "&kp" and not key["params"][0].get("params"):
        return key["params"][0]["value"], None
    if v == "Custom":
        raw = key["params"][0]["value"].strip()
        m = HOLD_LAYER.match(raw)
        if m:
            return m.group(2) or "0", m.group(1)
        if raw == "&parang_left":
            return "LPAR", None
        if raw == "&parang_right":
            return "RPAR", None
        for rx, g in TAP_FORMS:
            m = rx.match(raw)
            if m:
                return m.group(g), None
    return "0", None


def regenerate_base_table(d, layers, base):
    """Rewrite the KEY_/LAY_ table and the home row helper layers from `base`."""
    rows = [tap_and_layer(k) for k in layers[base]]
    lines = [f"#if defined(LAYER_{base}) && LAYER_{base} == 0"]
    for name, (tap, lay) in zip(POS_NAMES, rows):
        lines.append(f"  #define KEY_{name} {tap}")
        if lay:
            lines.append(f"  #define LAY_{name} {lay}")
    lines.append("#endif")
    cdb = d["custom_defined_behaviors"]
    block = re.compile(rf"#if defined\(LAYER_{base}\) && LAYER_{base} == 0\n.*?\n#endif", re.S)
    assert block.search(cdb), f"no KEY_ table for {base}"
    d["custom_defined_behaviors"] = block.sub(lambda _: "\n".join(lines), cdb, count=1)

    layer_deco = {"label": "Layer", "icon": "fa-circle", "background": "#d1c4e9"}
    tap_deco = {"label": "Tap", "icon": "tb-circle-dot", "background": "#eeeeee"}
    for helper in ("LeftPinky", "LeftRingy", "LeftMiddy", "LeftIndex",
                   "RightPinky", "RightRingy", "RightMiddy", "RightIndex"):
        tap_rx = re.compile(r"^&(\w+_tap) KEY_\w+$")
        tap_behavior = None
        for k in layers[helper]:
            m = tap_rx.match(k["params"][0]["value"]) if k["value"] == "Custom" else None
            if m:
                tap_behavior = m.group(1)
                break
        for i, k in enumerate(layers[helper]):
            raw = k["params"][0]["value"] if k["value"] == "Custom" else ""
            if not (raw.startswith("&mo LAY_") or tap_rx.match(raw)):
                continue
            name = POS_NAMES[i]
            if rows[i][1]:
                layers[helper][i] = custom(f"&mo LAY_{name}", **layer_deco)
            else:
                layers[helper][i] = custom(f"&{tap_behavior} KEY_{name}", **tap_deco)


FINGERPRINT = {"icon": "io-finger-print", "color": "#ffffff", "background": "#000000ff"}


def is_fingerprint(key):
    return key.get("decoration", {}).get("icon") == "io-finger-print"


def mark_holds(layers, names, base):
    """Fingerprint each layer where the keys that reach it are, and nowhere else.

    A held layer gets `&tog` (tap while holding locks it) on its hold keys, as
    Engrammer does; a toggled layer keeps its binding and only gets the mark.
    """
    holds, toggles = {}, {}
    for i, k in enumerate(layers[base]):
        lay = tap_and_layer(k)[1]
        if lay:
            holds.setdefault(lay.removeprefix("LAYER_"), []).append(i)
    for n in names:
        for i, k in enumerate(layers[n]):
            target = None
            if k["value"] == "&tog" and isinstance(k["params"][0]["value"], int):
                target = names[k["params"][0]["value"]]
            elif k["value"] == "Custom":
                m = re.fullmatch(r"&tog LAYER_(\w+)", k["params"][0]["value"].strip())
                target = m and m.group(1)
            if target and target != n and target not in holds:
                toggles.setdefault(target, []).append(i)
    # Layers reached some other way (home row helpers, Magic) keep their marks.
    unreached = {n: [] for n in names if n != base and n not in holds and n not in toggles
                 and n != "Magic" and not re.fullmatch(r"(Left|Right)(Pinky|Ringy|Middy|Index)", n)}
    for n, positions in {**holds, **toggles, **unreached}.items():
        layer = layers[n]
        for i, k in enumerate(layer):
            stale = is_fingerprint(k) or (k["value"] == "Custom" and k["params"][0]["value"] == f"&tog LAYER_{n}")
            if stale and i not in positions:
                layer[i] = copy.deepcopy(NONE)
        for i in positions:
            if n in holds:
                layer[i] = custom(f"&tog LAYER_{n}", **FINGERPRINT)
            else:
                layer[i] = {**layer[i], "decoration": dict(FINGERPRINT)}


def main(src, dst):
    d = json.load(open(src))
    names = d["layer_names"]
    old_index = {n: i for i, n in enumerate(names)}
    keep = [n for n in names if n not in REMOVE]
    keep.insert(keep.index("Number") + 1, "Digits")
    keep.insert(keep.index("Digits") + 1, "Umlaut")
    remap = {old_index[n]: i for i, n in enumerate(keep) if n in old_index}

    def fix_refs(key):
        if key["value"] in LAYER_REF:
            p = key["params"][0]
            if isinstance(p["value"], int):
                if p["value"] not in remap:
                    return copy.deepcopy(NONE)
                p["value"] = remap[p["value"]]
        return key

    layers = {n: [fix_refs(k) for k in d["layers"][old_index[n]]] for n in keep if n in old_index}

    # Dvorak: number row gone, pinky column freed, new thumbs.
    dv = layers["Dvorak"]
    for i in [*range(11, 21), 33, 34, 45, 46, 63, 54]:
        dv[i] = copy.deepcopy(NONE)
    dv[68] = kp("EQUAL")
    dv[75] = kp("SLASH")
    dv[53] = copy.deepcopy(NONE)  # free: to be decided
    dv[55] = custom("&tog LAYER_Dofus_base", label="Dofus", background=THUMB,
                    description="Toggle the Dofus layer.")
    dv[56] = kp("MINUS")
    dv[69] = custom("&space LAYER_Cursor SPACE", label="Space", icon="tb-activity", background=THUMB,
                    description="Hold for Cursor layer. Tap for Spacebar.")
    dv[70] = custom("&thumb LAYER_Digits TAB", label="Tab", icon="tb-numbers", background=THUMB,
                    description="Hold for Digits layer. Tap for Tab.")
    dv[73] = custom("&thumb LAYER_Digits BACKSPACE", label="Bksp", icon="tb-numbers", background=THUMB,
                    description="Hold for Digits layer. Tap for Backspace.")
    dv[72] = custom("&mo LAYER_Umlaut", label="Umlaut", icon="tb-language", background=THUMB,
                    description="Hold for Umlaut layer: ä ö ü ß on a o u s.")
    dv[71] = custom("&mo LAYER_Number", label="Numpad", icon="tb-numbers", background=THUMB,
                    description="Hold for Number layer (numpad).")

    # Digits: the number row one row lower, home row mods; Number keeps the numpad.
    num = [copy.deepcopy(NONE) for _ in range(80)]
    digit = "#00d7e0"
    for pos, n in zip([23, 24, 25, 26, 27, 28, 29, 30, 31, 32], "1234567890"):
        num[pos] = kp("N" + n, background=digit)
    for pos, finger in zip([35, 36, 37, 38], ["PINKY", "RINGY", "MIDDY", "INDEX"]):
        num[pos] = copy.deepcopy(layers["Cursor"][pos])
        num[mirror(pos)] = custom(f"&kp RIGHT_{finger}_MOD", **{**layers["Cursor"][pos]["decoration"], "icon": "fa-align-right"})
    for pos in (70, 73):
        num[pos] = copy.deepcopy(TRANS)
    layers["Digits"] = num

    # Umlaut: AltGr letters of the host's `us altgr-intl` on the Dvorak a o u s keys;
    # right home row mods (index = Shift) for capitals.
    uml = [copy.deepcopy(NONE) for _ in range(80)]
    letter = "#ffd54f"
    for pos, (code, glyph) in {35: ("Q", "ä"), 36: ("P", "ö"), 38: ("Y", "ü"), 44: ("S", "ß")}.items():
        uml[pos] = {"value": "&kp", "params": [{"value": "RA", "params": [{"value": code}]}],
                    "decoration": {"label": glyph, "background": letter}}
    for pos in (41, 42, 43):
        uml[pos] = copy.deepcopy(num[pos])
    layers["Umlaut"] = uml


    # Magic: base layer selectors, no Factory/Typing toggles.
    mg = layers["Magic"]
    mg[10] = custom("&to 0", label="Dvorak")
    mg[11] = custom("&to LAYER_Dofus_base", label="Dofus")
    mg[12] = copy.deepcopy(NONE)

    regenerate_base_table(d, layers, "Dvorak")
    mark_holds(layers, keep, "Dvorak")

    d["layer_names"] = keep
    d["layers"] = [layers[n] for n in keep]
    d["parent_uuid"] = d.get("uuid")
    d["uuid"] = str(uuid.uuid4())
    d["title"] = "Engrammer Dvorak restart draft"
    json.dump(d, open(dst, "w"), indent=2)

    # Report layer references in raw Custom strings that still name removed layers.
    for n in keep:
        for i, k in enumerate(d["layers"][keep.index(n)]):
            for p in k.get("params", []):
                for r in REMOVE:
                    if re.search(rf"LAYER_{r}\b", str(p.get("value"))):
                        print(f"warning: {n}[{i}] still references {r}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
