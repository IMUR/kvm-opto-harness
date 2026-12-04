#!/usr/bin/env python3
"""Generate atx-opto.kicad_sch (KiCad 7 format) from a coordinate description."""
import uuid, re, sys, os

OUT = os.path.join(os.path.dirname(__file__), "..", "atx-opto.kicad_sch")
SYMDIR = "/usr/share/kicad/symbols"
NS = uuid.UUID("6f1d0c1e-7a57-4c2b-9d0e-a7c0b0a7a001")
_n = [0]


def uid(tag=None):
    if tag is None:
        _n[0] += 1
        tag = f"auto{_n[0]}"
    return str(uuid.uuid5(NS, tag))


ROOT = uid("root-sheet")


def grab(lib, name):
    s = open(f"{SYMDIR}/{lib}.kicad_sym").read()
    i = s.find(f'(symbol "{name}"')
    d = 0
    j = i
    while True:
        if s[j] == "(":
            d += 1
        elif s[j] == ")":
            d -= 1
            if d == 0:
                break
        j += 1
    t = s[i : j + 1]
    return t.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)


LIBS = [
    ("Device", "R"),
    ("Isolator", "PC817"),
    ("Connector_Generic", "Conn_01x04"),
    ("Connector_Generic", "Conn_01x06"),
    ("power", "GND"),
    ("Mechanical", "MountingHole"),
]

FP = {
    "R": "Resistor_THT:R_Axial_DIN0204_L3.6mm_D1.6mm_P7.62mm_Horizontal",
    "U": "Package_DIP:DIP-4_W7.62mm",
    "J1": "Connector_Molex:Molex_PicoBlade_53047-0410_1x04_P1.25mm_Vertical",
    "JM": "Connector_Molex:Molex_PicoBlade_53047-0610_1x06_P1.25mm_Vertical",
    "H": "MountingHole:MountingHole_3.2mm_M3",
}

items = []


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


SEGS = []
JUNCS = []


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        SEGS.append((tuple(a), tuple(b)))


def flush_wires():
    """Emit wires, split at every junction so each junction sits on wire ends."""
    def inside(p, a, b):
        if a[0] == b[0] == p[0]:
            return min(a[1], b[1]) < p[1] < max(a[1], b[1])
        if a[1] == b[1] == p[1]:
            return min(a[0], b[0]) < p[0] < max(a[0], b[0])
        return False
    segs = list(SEGS)
    changed = True
    while changed:
        changed = False
        for i, (a, b) in enumerate(segs):
            for j in JUNCS:
                if inside(j, a, b):
                    segs[i:i + 1] = [(a, j), (j, b)]
                    changed = True
                    break
            if changed:
                break
    for a, b in segs:
        items.append(
            f"  (wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])}))\n"
            f"    (stroke (width 0) (type default))\n    (uuid {uid()})\n  )"
        )


def junction(x, y):
    JUNCS.append((x, y))
    items.append(f"  (junction (at {f(x)} {f(y)}) (diameter 0) (color 0 0 0 0)\n    (uuid {uid()})\n  )")


def dash(a, b):
    items.append(
        f"  (polyline (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])}))\n"
        f"    (stroke (width 0.3) (type dash))\n    (uuid {uid()})\n  )"
    )


def text(s, x, y, size=1.27, just="left bottom", bold=False):
    s = s.replace("\n", "\\n").replace('"', '\\"')
    b = " bold" if bold else ""
    items.append(
        f'  (text "{s}" (at {f(x)} {f(y)} 0)\n'
        f"    (effects (font (size {size} {size}){b}) (justify {just}))\n    (uuid {uid()})\n  )"
    )


def label(name, x, y, ang=0):
    just = "left bottom" if ang == 0 else "right bottom"
    items.append(
        f'  (label "{name}" (at {f(x)} {f(y)} {ang}) (fields_autoplaced)\n'
        f"    (effects (font (size 1.27 1.27)) (justify {just}))\n    (uuid {uid()})\n  )"
    )


def prop(name, val, x, y, ang=0, hide=False, just=None):
    h = " hide" if hide else ""
    j = f" (justify {just})" if just else ""
    val = val.replace('"', '\\"')
    return (
        f'    (property "{name}" "{val}" (at {f(x)} {f(y)} {ang})\n'
        f"      (effects (font (size 1.27 1.27)){j}{h})\n    )"
    )


def symbol(lib_id, ref, value, x, y, ang=0, mirror=None, pins=(), fp="", ds="~",
           refpos=None, valpos=None, dnp=False, power=False, in_bom=True):
    rp = refpos or (x, y - 5.08, 0, None)
    vp = valpos or (x, y + 5.08, 0, None)
    m = f" (mirror {mirror})" if mirror else ""
    out = [
        f'  (symbol (lib_id "{lib_id}") (at {f(x)} {f(y)} {ang}){m} (unit 1)\n'
        f"    (in_bom {'yes' if in_bom else 'no'}) (on_board yes) (dnp {'yes' if dnp else 'no'})\n"
        f"    (uuid {uid('sym-' + ref)})",
        prop("Reference", ref, rp[0], rp[1], rp[2], hide=power, just=rp[3]),
        prop("Value", value, vp[0], vp[1], vp[2], just=vp[3]),
        prop("Footprint", fp, x, y, 0, hide=True),
        prop("Datasheet", ds, x, y, 0, hide=True),
    ]
    for p in pins:
        out.append(f'    (pin "{p}" (uuid {uid(f"pin-{ref}-{p}")}))')
    out.append(
        f'    (instances\n      (project "atx-opto"\n        (path "/{ROOT}"\n'
        f'          (reference "{ref}") (unit 1)\n        )\n      )\n    )\n  )'
    )
    items.append("\n".join(out))


_g = [0]


def gnd(x, y, ang=0):
    _g[0] += 1
    if ang == 0:
        vp = (x, y + 3.81, 0, None)
    else:  # pointing right
        vp = (x + 5.08, y, 90, None)
    symbol("power:GND", f"#PWR0{_g[0]}", "GND", x, y, ang, pins=("1",), valpos=vp,
           power=True, in_bom=False, refpos=(x, y + 6.35, 0, None))


def R(ref, val, x, y, horiz=True, ang=None, dnp=False):
    a = ang if ang is not None else (90 if horiz else 0)
    if a in (90, 270):
        rp = (x, y - 2.54, 90, None)
        vp = (x, y + 2.54, 90, None)
    else:
        rp = (x + 2.54, y - 1.27, 0, "left")
        vp = (x + 2.54, y + 1.27, 0, "left")
    symbol("Device:R", ref, val, x, y, a, pins=("1", "2"), fp=FP["R"], refpos=rp, valpos=vp, dnp=dnp)


def U(ref, x, y, mirror=False, dnp=False):
    symbol("Isolator:PC817", ref, "PC817", x, y, 0, mirror="y" if mirror else None,
           pins=("1", "2", "3", "4"), fp=FP["U"],
           ds="http://www.soselectronic.cz/a_info/resource/d/pc817.pdf",
           refpos=(x - 5.08, y - 6.35, 0, "right" if mirror else "left"),
           valpos=(x + 5.08, y - 6.35, 0, "left" if mirror else "right"), dnp=dnp)


# ------------------------------------------------------------------ layout
UX = 139.7
ROWS = {"PWR": 50.8, "LED": 88.9, "RST": 127.0}
XL, XR = UX - 7.62, UX + 7.62          # opto pin columns
XBUS = 71.12                            # vertical fan-out from J1
XJ = 203.2                              # 2x2 header symbol x


def drive_channel(tag, uy, uref, rs, rg, j1pin_y, dnp):
    """KVM drives the opto LED; transistor closes a switch pair on the target."""
    ya, yb = uy - 2.54, uy + 2.54
    U(uref, UX, uy, dnp=dnp)
    R(rs, "390", 114.3, ya, dnp=dnp)                    # series
    R(rg, "10k", 99.06, uy + 5.08, horiz=False, dnp=dnp)  # boot guard
    # J1 pin -> vertical bus -> row
    wire((55.88, j1pin_y), (XBUS, j1pin_y), (XBUS, ya), (110.49, ya))
    junction(99.06, ya)
    wire((99.06, ya), (99.06, uy + 1.27))
    wire((99.06, uy + 8.89), (99.06, uy + 11.43))
    gnd(99.06, uy + 11.43)
    wire((118.11, ya), (XL, ya))
    wire((XL, yb), (XL, uy + 11.43))
    gnd(XL, uy + 11.43)
    label(f"{tag}_DRV", 78.74, ya)
    label(f"{tag}_A", 121.92, ya)
    target_header(tag + "_SW", uy, XR, XR)


def target_header(tag, uy, xplus, xminus):
    """Rails end at net labels; the single 1x6 connector J2 picks them up below."""
    ya, yb = uy - 2.54, uy + 2.54
    wire((xplus, ya), (190.5, ya))
    wire((xminus, yb), (190.5, yb))
    label(f"{tag}+", 190.5, ya)
    label(f"{tag}-", 190.5, yb)


# J1, KVM header (mirrored so pins face right)
J1Y = 83.82
symbol("Connector_Generic:Conn_01x04", "J1", "KVM", 50.8, J1Y, 0, mirror="y",
       pins=("1", "2", "3", "4"), fp=FP["J1"],
       refpos=(50.8, J1Y - 7.62, 0, None), valpos=(50.8, J1Y + 10.16, 0, None))
j1 = {1: J1Y - 2.54, 2: J1Y, 3: J1Y + 2.54, 4: J1Y + 5.08}
for n, s in ((1, "PWR"), (2, "GND"), (3, "LED"), (4, "RST")):
    text(s, 43.18, j1[n] + 0.6, just="right bottom")

# channel 1: power button
drive_channel("PWR", ROWS["PWR"], "U1", "R1", "R2", j1[1], dnp=False)
# channel 3: reset (footprints only)
drive_channel("RST", ROWS["RST"], "U3", "R4", "R5", j1[4], dnp=True)

# J1 ground
wire((55.88, j1[2]), (63.5, j1[2]))
gnd(63.5, j1[2], 90)

# channel 2: power-LED sense (opto mirrored: LED on the target side)
uy = ROWS["LED"]
ya, yb = uy - 2.54, uy + 2.54
U("U2", UX, uy, mirror=True)
wire((55.88, j1[3]), (XL, ya))                 # collector -> J1 LED, straight across
label("LED_SENSE", 78.74, ya)
wire((XL, yb), (XL, uy + 11.43))
gnd(XL, uy + 11.43)
R("R3", "390", 165.1, ya, ang=270)             # pin 1 on the header side
wire((XR, ya), (161.29, ya))
label("PLED_A", 151.13, ya)
target_header("PLED", uy, 168.91, XR)

# J2: motherboard side, one PicoBlade 1x6 (pin order = PWR+ PWR- LED+ LED- RST+ RST-)
J2X, J2Y = 243.84, 76.2
symbol("Connector_Generic:Conn_01x06", "J2", "MOBO", J2X, J2Y, 0,
       pins=("1", "2", "3", "4", "5", "6"), fp=FP["JM"],
       refpos=(J2X + 2.54, J2Y - 1.0, 0, "left"), valpos=(J2X + 2.54, J2Y + 15.0, 0, "left"))
for k, nm in enumerate(("PWR_SW+", "PWR_SW-", "PLED+", "PLED-", "RST_SW+", "RST_SW-")):
    y = J2Y - 5.08 + 2.54 * k
    wire((J2X - 5.08, y), (228.6, y))
    label(nm, 228.6, y, 180)

# mounting holes
for i, hx in enumerate((231.14, 241.3, 251.46, 261.62)):
    symbol("Mechanical:MountingHole", f"H{i+1}", "M3", hx, 157.48, 0, fp=FP["H"],
           refpos=(hx, 153.67, 0, None), valpos=(hx, 161.29, 0, None), in_bom=False)

# isolation barrier, drawn only between the opto bodies
for a, b in ((30.48, 41.91), (58.42, 80.01), (96.52, 118.11), (134.62, 147.32)):
    dash((UX, a), (UX, b))
text("ISOLATION BARRIER - no copper, no wire, no shared net crosses this line",
     UX, 29.21, just="bottom", size=1.5)
text("KVM SIDE  (ESP32-P4, referenced to P4 GND)", 96.52, 36.83, size=2.0, just="bottom", bold=True)
text("TARGET SIDE  (front-panel header or Pi; floating w.r.t. P4)", 190.5, 36.83, size=2.0,
     just="bottom", bold=True)

text("POWER BUTTON   P4 -> target\nGPIO high = press. R2 holds it off during P4 boot.",
     78.74, 43.18, size=1.27)
text("POWER-LED SENSE   target -> P4\nTarget on = LED_SENSE low. Internal pull-up only.",
     78.74, 81.28, size=1.27)
text("RESET   P4 -> target   (U3, R4, R5 NOT FITTED)\nJ2 pins 5/6 alone still pass the chassis switch through (via the lead).",
     78.74, 119.38, size=1.27)

text("J2: one PicoBlade 1.25 mm 1x6 to the motherboard side. Pins: 1 PWR+, 2 PWR-, 3 LED+, 4 LED-, 5 RST+, 6 RST-.\n"
     "Break out to three 2-pin pairs with dual 2.54 mm legs: one to the motherboard header, one to take the chassis plug.",
     177.8, 152.4, size=1.27)

text(
    "NOTES\n"
    "1. As-built firmware defaults: PWR = GPIO 21, LED = GPIO 22, RST = GPIO 20 (dummy until channel 3 is fitted).\n"
    "2. GND on J1 is the only P4 ground on the board. No target-side pin is tied to it.\n"
    "3. Collector (+ pins of J2: 1 and 5) goes to the switch pin that idles high (~3.3 V in soft-off).\n"
    "4. Pin 3 (+) of J2 goes to the LED rail side; pin 4 (-) to its return.\n"
    "5. R1 = R3 = R4 = 390R, R2 = R5 = 10k, all 1/8 W. No external pull-up on LED_SENSE.",
    25.4, 172.72, size=1.27,
)

flush_wires()

HEADER = f"""(kicad_sch (version 20230121) (generator eeschema)

  (uuid {ROOT})

  (paper "A4")

  (title_block
    (title "ATX opto harness")
    (date "2026-11-27")
    (rev "A")
    (comment 1 "KVM-to-ATX opto-isolated power button and power-LED sense")
    (comment 2 "PCB form of the as-built two-PC817 harness; reset channel footprints only")
  )

  (lib_symbols
"""

body = HEADER
for lib, name in LIBS:
    t = grab(lib, name)
    body += "    " + t.replace("\n", "\n  ") + "\n"
body += "  )\n\n"
body += "\n".join(items)
body += '\n\n  (sheet_instances\n    (path "/" (page "1"))\n  )\n)\n'
open(OUT, "w").write(body)
print("wrote", os.path.abspath(OUT), len(items), "items")
