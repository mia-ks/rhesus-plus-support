#!/usr/bin/env python3
"""Writes icons.blood from Lucide's SVG files (ISC licence): tools/icons.py <folder of lucide-static icons>"""
import re, sys, os
import xml.etree.ElementTree as ET
folder = sys.argv[1]
DISCORD = open(os.path.join(os.path.dirname(__file__), "discord.path")).read().strip()
solid = [("DISCORD", None), ("SEND", "send-horizontal"), ("STAR_FULL", "star"), ("ZAP_FULL", "zap"), ("PLAY", "play")]
line = """house inbox bell layout-grid search sliders-horizontal list-filter tag bot arrow-left arrow-right arrow-up-right arrow-down
chevron-right chevron-down chevron-up check check-check x plus ellipsis ellipsis-vertical info eye eye-off clock alarm-clock user user-plus
user-minus users shield shield-check triangle-alert circle-alert circle-check circle-x bug package zap list-checks chart-column settings
settings-2 log-in log-out key-round copy external-link link unlink refresh-cw reply sticky-note ear message-square message-circle
messages-square paperclip image file-text file-code download share-2 git-merge split chevrons-up hand pause trash-2 pencil star
thumbs-down thumbs-up at-sign history rocket gamepad-2 globe palette moon sun monitor snowflake wrench graduation-cap folder badge-check
rotate-ccw calendar flag ban lock activity circle circle-dot type sparkles smartphone cloud-off git-pull-request circle-dot-dashed
clipboard-paste save layers cpu flame arrow-down-up smile minus maximize-2 volume-2 volume-x languages""".split()
def num(v): return re.sub(r"\.0+$", "", f"{v:.4f}".rstrip("0").rstrip(".") if "." in f"{v:.4f}" else f"{v}")
def alone(d):
    """A path that starts with `m` starts at 0,0, but once joined to others it wouldn't any more."""
    m = re.match(r"m\s*(-?[\d.]+)[\s,]*(-?(?:\d+\.?\d*|\.\d+))\s*(.*)$", d, re.S)
    if not m: return d
    rest = m[3]
    return f"M{m[1]} {m[2]}" + ("l" + rest if rest and rest[0] in "-.0123456789" else rest)
def shape(e):
    t = e.tag.split("}")[1]; g = lambda k, d=0.0: float(e.get(k, d))
    if t == "path": return alone(e.get("d"))
    if t == "circle" or t == "ellipse":
        rx = g("r") if t == "circle" else g("rx"); ry = g("r") if t == "circle" else g("ry")
        x, y = g("cx"), g("cy")
        return f"M{num(x-rx)} {num(y)}a{num(rx)} {num(ry)} 0 1 0 {num(2*rx)} 0a{num(rx)} {num(ry)} 0 1 0 {num(-2*rx)} 0z"
    if t == "line": return f"M{num(g('x1'))} {num(g('y1'))}L{num(g('x2'))} {num(g('y2'))}"
    if t in ("polyline", "polygon"):
        p = re.findall(r"-?[\d.]+", e.get("points"))
        return "M" + "L".join(f"{p[i]} {p[i+1]}" for i in range(0, len(p), 2)) + ("z" if t == "polygon" else "")
    if t == "rect":
        x, y, w, h = g("x"), g("y"), g("width"), g("height"); r = g("rx", e.get("ry", 0))
        if r == 0: return f"M{num(x)} {num(y)}h{num(w)}v{num(h)}h{num(-w)}z"
        return (f"M{num(x+r)} {num(y)}h{num(w-2*r)}a{num(r)} {num(r)} 0 0 1 {num(r)} {num(r)}v{num(h-2*r)}a{num(r)} {num(r)} 0 0 1 {num(-r)} {num(r)}"
                f"h{num(2*r-w)}a{num(r)} {num(r)} 0 0 1 {num(-r)} {num(-r)}v{num(2*r-h)}a{num(r)} {num(r)} 0 0 1 {num(r)} {num(-r)}z")
    raise SystemExit(f"{t}?")
def read(name, first=False):
    r = [shape(e) for e in ET.parse(f"{folder}/{name}.svg").getroot()]
    return max(r, key=len) if first else " ".join(r)
rows = [(n, DISCORD if f is None else read(f, True)) for n, f in solid] + [(n.upper().replace("-", "_"), read(n)) for n in line]
names = [n for n, _ in rows]
assert len(set(names)) == len(names)
out = ["/// Written by tools/icons.py from Lucide (ISC licence): 24 by 24, drawn with lines 2 thick.", "namespace support", "",
       "/// The first few are filled instead.", f"pub const SOLID: u64 = {len(solid)}", ""]
out += [f"pub const I_{n}: u32 = {i}" for i, n in enumerate(names)]
out += ["", f"pub const ICONS: [str; {len(rows)}] = ["] + [f'    "{d}",' for _, d in rows] + ["]", ""]
open(os.path.join(os.path.dirname(__file__), "..", "icons.blood"), "w").write("\n".join(out))
print(len(rows), "icons")
