#!/usr/bin/env python3
"""Generate atx-opto.kicad_sch for rev 3 version B (SMD, indicators, USB protection).

Net-label style: every symbol pin gets a 2.54 mm stub ending in a local label, so the
connectivity is exactly the NETS table below and tools/netcheck.py can prove it.
"""
import uuid, re, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "atx-opto.kicad_sch")
SYMDIR = "/usr/share/kicad/symbols"
NS = uuid.UUID("6f1d0c1e-7a57-4c2b-9d0e-a7c0b0a7a003")
_n = [0]


def uid(tag=None):
    if tag is None:
        _n[0] += 1
        tag = f"auto{_n[0]}"
    return str(uuid.uuid5(NS, tag))


ROOT = uid("root-sheet")


def grab(lib, name, newname=None):
    s = open(f"{SYMDIR}/{lib}.kicad_sym").read()
    i = s.find(f'(symbol "{name}"')
    d, j = 0, i
    while True:
        if s[j] == "(":
            d += 1
        elif s[j] == ")":
            d -= 1
            if d == 0:
                break
        j += 1
    t = s[i: j + 1]
    nn = newname or name
    t = t.replace(f'(symbol "{name}"', f'(symbol "{lib}:{nn}"', 1)
    if newname:  # sub-unit symbols carry the parent name as a prefix
        t = t.replace(f'(symbol "{name}_', f'(symbol "{nn}_')
    return t


# LM66100 ideal diode (TI, SC-70-6 / DCK): 1 VIN, 2 GND, 3 CE (to VOUT for reverse blocking), 4 NC, 5 ST (to GND), 6 VOUT
LM66100 = '''(symbol "atx-opto:LM66100" (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 7.62 0) (effects (font (size 1.27 1.27))))
      (property "Value" "LM66100" (at 0 -7.62 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "Package_TO_SOT_SMD:SOT-363_SC-70-6" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "https://www.ti.com/lit/ds/symlink/lm66100.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "LM66100_0_1"
        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))
        (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27) (xy 1.27 0) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
        (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "LM66100_1_1"
        (pin power_in line (at -7.62 2.54 0) (length 2.54) (name "VIN" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin power_in line (at -2.54 -7.62 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
        (pin input line (at 7.62 -2.54 180) (length 2.54) (name "~{CE}" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
        (pin no_connect line (at -7.62 -2.54 0) (length 2.54) hide (name "NC" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
        (pin open_collector line (at 2.54 -7.62 90) (length 2.54) (name "~{ST}" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
        (pin power_out line (at 7.62 2.54 180) (length 2.54) (name "VOUT" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
      )
    )'''

LIBS = [
    ("Device", "R", None), ("Device", "LED", None), ("Device", "Polyfuse", None),
    ("Isolator", "PC817", None), ("Connector_Generic", "Conn_01x04", None),
    ("Connector_Generic", "Conn_01x06", None), ("Switch", "SW_SPDT", None),
    ("Jumper", "SolderJumper_2_Open", None), ("Connector", "USB_C_Receptacle_USB2.0_16P", None),
    ("Mechanical", "MountingHole", None), ("Device", "C", None),
]
LIBTEXT = {f"{lib}:{nn or n}": grab(lib, n, nn) for lib, n, nn in LIBS}
LIBTEXT["atx-opto:LM66100"] = LM66100


def pins_of(libtext):
    out = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s*\(length ([\d.]+)\).*?\(number "([^"]+)"', libtext, re.S):
        out[m.group(5)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)))
    return out


PINS = {k: pins_of(v) for k, v in LIBTEXT.items()}

FP = {
    "R": "Resistor_SMD:R_0805_2012Metric",
    "LED": "LED_SMD:LED_0805_2012Metric",
    "U": "Package_DIP:SMDIP-4_W9.53mm",
    "J4P": "Connector_Molex:Molex_PicoBlade_53261-0471_1x04-1MP_P1.25mm_Horizontal",
    "J6P": "Connector_Molex:Molex_PicoBlade_53261-0671_1x06-1MP_P1.25mm_Horizontal",
    "USBC": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    "SW": "atx-opto:SW_Slide_SPDT_SMD_RA_DualFit",
    "R0603": "Resistor_SMD:R_0603_1608Metric",
    "F": "Fuse:Fuse_1206_3216Metric",
    "JP": "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SOT23_6": "Package_TO_SOT_SMD:SOT-23-6",
    "H": "MountingHole:MountingHole_2.7mm_M2.5",
}

items = []


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def xform(px, py, ang):
    """lib point (y up) -> screen offset (y down) for a symbol rotated by ang (CCW)."""
    x, y = px, -py
    a = math.radians(ang)
    c, s = round(math.cos(a)), round(math.sin(a))
    return (x * c + y * s, -x * s + y * c)


def wire(a, b):
    items.append(f"  (wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])}))\n"
                 f"    (stroke (width 0) (type default))\n    (uuid {uid()})\n  )")


def label(name, x, y, ang):
    just = "left bottom" if ang in (0, 90) else "right bottom"
    items.append(f'  (label "{name}" (at {f(x)} {f(y)} {ang}) (fields_autoplaced)\n'
                 f"    (effects (font (size 1.27 1.27)) (justify {just}))\n    (uuid {uid()})\n  )")


def noconnect(x, y):
    items.append(f"  (no_connect (at {f(x)} {f(y)}) (uuid {uid()}))")


def text(s, x, y, size=1.27, just="left bottom", bold=False):
    s = s.replace("\n", "\\n").replace('"', '\\"')
    b = " bold" if bold else ""
    items.append(f'  (text "{s}" (at {f(x)} {f(y)} 0)\n'
                 f"    (effects (font (size {size} {size}){b}) (justify {just}))\n    (uuid {uid()})\n  )")


def dash(a, b):
    items.append(f"  (polyline (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])}))\n"
                 f"    (stroke (width 0.3) (type dash))\n    (uuid {uid()})\n  )")


def prop(name, val, x, y, ang=0, hide=False):
    h = " hide" if hide else ""
    val = val.replace('"', '\\"')
    return (f'    (property "{name}" "{val}" (at {f(x)} {f(y)} {ang})\n'
            f"      (effects (font (size 1.27 1.27)){h})\n    )")


def part(lib_id, ref, value, x, y, ang=0, nets=None, fp="", ds="~", dnp=False, in_bom=True,
         refoff=(0, -7.0), valoff=(0, 7.0)):
    """Place a symbol and hang a stub + label (or a no-connect) on every pin."""
    pins = PINS[lib_id]
    out = [f'  (symbol (lib_id "{lib_id}") (at {f(x)} {f(y)} {ang}) (unit 1)\n'
           f"    (in_bom {'yes' if in_bom else 'no'}) (on_board yes) (dnp {'yes' if dnp else 'no'})\n"
           f"    (uuid {uid('sym-' + ref)})",
           prop("Reference", ref, x + refoff[0], y + refoff[1]),
           prop("Value", value, x + valoff[0], y + valoff[1]),
           prop("Footprint", fp, x, y, 0, hide=True),
           prop("Datasheet", ds, x, y, 0, hide=True)]
    for p in pins:
        out.append(f'    (pin "{p}" (uuid {uid(f"pin-{ref}-{p}")}))')
    out.append(f'    (instances\n      (project "atx-opto"\n        (path "/{ROOT}"\n'
               f'          (reference "{ref}") (unit 1)\n        )\n      )\n    )\n  )')
    items.append("\n".join(out))
    for num, (px, py, pa) in pins.items():
        dx, dy = xform(px, py, ang)
        cx, cy = x + dx, y + dy
        ox, oy = xform(-math.cos(math.radians(pa)), -math.sin(math.radians(pa)), ang)
        net = (nets or {}).get(num)
        if net is None:
            noconnect(cx, cy)
            continue
        ex, ey = cx + 2.54 * ox, cy + 2.54 * oy
        wire((cx, cy), (ex, ey))
        la = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(round(ox), round(oy))]
        label(net, ex, ey, la)


R = lambda ref, val, x, y, a, n1, n2: part("Device:R", ref, val, x, y, a, {"1": n1, "2": n2}, FP["R"],
                                           refoff=(4.0, -1.3) if a == 0 else (0, -3.0),
                                           valoff=(4.0, 1.3) if a == 0 else (0, 3.0))
LED = lambda ref, val, x, y, k, an: part("Device:LED", ref, val, x, y, 0, {"1": k, "2": an}, FP["LED"],
                                         refoff=(0, -4.0), valoff=(0, 4.0))
OPTO = lambda ref, x, y, n: part("Isolator:PC817", ref, "PC817 (SMD, gull-wing)", x, y, 0,
                                 dict(zip("1234", n)), FP["U"], refoff=(0, -7.6), valoff=(0, 7.6))

# ------------------------------------------------------------------ KVM side -> optos -> target side
UX = 129.54
part("Connector_Generic:Conn_01x04", "J1", "KVM (P4 ATX)", 30.48, 88.9, 0,
     {"1": "PWR_DRV", "2": "GND", "3": "LED_SENSE", "4": "RST_DRV"}, FP["J4P"], refoff=(0, -6.0), valoff=(0, 10.0))
part("Connector_Generic:Conn_01x06", "J2", "MOBO", 238.76, 88.9, 0,
     {"1": "RST_SW-", "2": "RST_SW+", "3": "PLED-", "4": "PLED+", "5": "PWR_SW-", "6": "PWR_SW+"}, FP["J6P"],
     refoff=(0, -8.5), valoff=(0, 12.0))

# power button: GPIO -> 390 -> opto LED; 10k boot guard; 1k + LED = "command sent"
R("R1", "390", 91.44, 45.72, 90, "PWR_DRV", "PWR_A")
R("R2", "10k", 73.66, 55.88, 0, "PWR_DRV", "GND")
R("R4", "1k", 91.44, 60.96, 90, "PWR_DRV", "PWR_LED")
LED("D3", "yellow 0805", 104.14, 71.12, "GND", "PWR_LED")
OPTO("U1", UX, 50.8, ("PWR_A", "GND", "PWR_SW-", "PWR_SW+"))

# power-LED sense: target PLED -> 390 -> D2 (bypass JP1) -> opto LED; transistor pulls GPIO low
OPTO("U2", UX, 88.9, ("PLED_A", "PLED-", "GND", "LED_SENSE"))
R("R3", "390", 167.64, 83.82, 90, "PLED+", "PLED_R")
LED("D2", "green 0805", 195.58, 83.82, "PLED_A", "PLED_R")
part("Jumper:SolderJumper_2_Open", "JP1", "bypass D2 (0603 pads, bridge or 0R)", 195.58, 96.52, 0, {"1": "PLED_A", "2": "PLED_R"}, FP["R0603"],
     refoff=(0, -3.5), valoff=(0, 3.5))

# reset: same shape as the power button
R("R6", "390", 91.44, 124.46, 90, "RST_DRV", "RST_A")
R("R5", "10k", 73.66, 134.62, 0, "RST_DRV", "GND")
R("R7", "1k", 91.44, 139.7, 90, "RST_DRV", "RST_LED")
LED("D4", "yellow 0805", 104.14, 144.78, "GND", "RST_LED")
OPTO("U3", UX, 129.54, ("RST_A", "GND", "RST_SW-", "RST_SW+"))

# ------------------------------------------------------------------ USB pass-through
part("Connector_Generic:Conn_01x04", "J3", "KVM USB (P4)", 30.48, 180.34, 0,
     {"1": "USB_V_KVM", "2": "USB_D-", "3": "USB_D+", "4": "USB_GND"}, FP["J4P"], refoff=(0, -6.0), valoff=(0, 10.0))
part("Connector:USB_C_Receptacle_USB2.0_16P", "J4", "USB-C 16P (HRO TYPE-C-31-M-12)", 264.16, 152.4, 180,
     {**{p: "USB_GND" for p in ("A1", "A12", "B1", "B12", "S1")}, **{p: "USB_V_TGT" for p in ("A4", "A9", "B4", "B9")},
      "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_D+", "B6": "USB_D+", "A7": "USB_D-", "B7": "USB_D-"},
     FP["USBC"], refoff=(0, -27.0), valoff=(0, -24.5))
part("Device:R", "R9", "5.1k", 228.6, 177.8, 0, {"1": "USB_CC1", "2": "USB_GND"}, FP["R0603"], refoff=(4.0, -1.3), valoff=(4.0, 1.3))
part("Device:R", "R10", "5.1k", 241.3, 177.8, 0, {"1": "USB_CC2", "2": "USB_GND"}, FP["R0603"], refoff=(4.0, -1.3), valoff=(4.0, 1.3))
part("Device:Polyfuse", "F1", "0.5 A hold 1206", 226.06, 147.32, 90, {"1": "USB_V_F", "2": "USB_V_TGT"}, FP["F"],
     refoff=(0, -3.5), valoff=(0, 3.5))
part("Switch:SW_SPDT", "SW1", "V SWITCH", 193.04, 147.32, 180, {"1": "USB_V_F", "2": "USB_V_SW"}, FP["SW"],
     refoff=(0, -6.5), valoff=(0, 6.5))
part("atx-opto:LM66100", "U6", "LM66100 ideal diode", 157.48, 147.32, 0,
     {"1": "USB_V_SW", "2": "USB_GND", "3": "USB_V_KVM", "5": "USB_GND", "6": "USB_V_KVM"},
     "Package_TO_SOT_SMD:SOT-363_SC-70-6", "https://www.ti.com/lit/ds/symlink/lm66100.pdf", refoff=(0, -9.0), valoff=(0, 11.5))
part("Device:C", "C1", "1uF 0603", 175.26, 160.02, 0, {"1": "USB_V_SW", "2": "USB_GND"}, "Capacitor_SMD:C_0603_1608Metric",
     refoff=(3.5, -1.3), valoff=(3.5, 1.3))
R("R8", "2.2k", 157.48, 165.1, 90, "USB_V_SW", "USB_V_LED")
LED("D1", "red 0805", 195.58, 165.1, "USB_GND", "USB_V_LED")
for i, hx in enumerate((246.38, 256.54, 266.7, 276.86)):
    part("Mechanical:MountingHole", f"H{i+1}", "M2.5", hx, 30.48, 0, {}, FP["H"], in_bom=False,
         refoff=(0, -3.0), valoff=(0, 3.0))

# ------------------------------------------------------------------ annotation
for a, b in ((33.0, 40.0), (60.0, 79.0), (98.0, 118.0), (139.0, 150.0)):
    dash((UX, a), (UX, b))
text("ISOLATION BARRIER - no copper, no wire, no shared net crosses this line", UX, 29.21, 1.5, "bottom")
text("KVM SIDE  (ESP32-P4, P4 GND)", 55.88, 35.56, 2.0, "left bottom", True)
text("TARGET SIDE  (front panel, floating)", 157.48, 35.56, 2.0, "left bottom", True)
text("POWER BUTTON  P4 -> target.  D3 = command sent (lights while GPIO is high).", 55.88, 40.64)
text("POWER-LED SENSE  target -> P4.  D2 lights when the target is on (powered by PLED).\n"
     "JP1 bridged = D2 bypassed (rev 2 behaviour) for 3.3 V PLED sources.", 152.4, 109.22)
text("RESET  P4 -> target.  D4 = command sent.", 55.88, 119.38)
text("USB PASS-THROUGH  (not isolated; USB_GND is its own net)\n"
     "Target VBUS -> F1 polyfuse -> SW1 (default OFF) -> U6 ideal diode -> P4 5 V.\n"
     "U6 (LM66100, CE tied to VOUT) blocks the P4 rail from back-feeding the target port; C1 is its input capacitor. D1 = target is powering the KVM.\n"
     "J4 USB-C: D+/D- pads tied for either plug orientation; R9/R10 = 5.1k Rd so a USB-C host turns VBUS on.", 25.4, 160.02)
text("NOTES\n"
     "1. Firmware defaults unchanged: PWR = GPIO 21, LED = GPIO 22 (internal pull-up only), RST = GPIO 20.\n"
     "2. J1, J2, J3 pinouts are identical to rev 2 (SMD PicoBlade 53261), so rev 2 cables fit. J4 is now an on-board USB-C.\n"
     "3. All parts SMD on the top side; only the USB-C shell tabs are through-hole.",
     25.4, 21.59)

# ------------------------------------------------------------------ write
HEADER = f"""(kicad_sch (version 20230121) (generator eeschema)

  (uuid {ROOT})

  (paper "A4")

  (title_block
    (title "ATX opto harness")
    (date "2026-12-10")
    (rev "3 VB")
    (comment 1 "SMD version with indicator LEDs and USB V-lane protection")
    (comment 2 "45 x 30 mm, stacks under the HDMI-to-CSI board; pin-compatible with rev 2")
  )

  (lib_symbols
"""
body = HEADER
for k, t in LIBTEXT.items():
    body += "    " + t.replace("\n", "\n  ") + "\n"
body += "  )\n\n" + "\n".join(items)
body += '\n\n  (sheet_instances\n    (path "/" (page "1"))\n  )\n)\n'
open(OUT, "w").write(body)
print("wrote", os.path.abspath(OUT), len(items), "items")
