#!/usr/bin/env python3
"""Generate every diagram in docs/img/ plus HUMAN-AI-DECISIONS.md at the repo root.

    python3 docs/img/make_diagrams.py

Hand-drawn diagrams (circuit, system, cable) need only Python 3.
Board maps are drawn from the real KiCad boards and need KiCad's pcbnew module;
they are skipped with a message if it is missing.
"""
import csv
import math
import os
from collections import Counter, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

FONT = "Helvetica, Arial, sans-serif"
INK = "#222222"
MUTED = "#555555"
KVM = "#1f4e79"
KVM_BG = "#eef4fb"
TGT = "#8a3b12"
TGT_BG = "#fbf1ea"
USB = "#5b3f8c"
USB_BG = "#f3effa"
OPT = "#9a9a9a"
LIGHT = "#c98a00"
# channel colours for the board maps
CH = OrderedDict([
    ("power", ("#2b6cb0", "Power button (U1, R1, R2)")),
    ("sense", ("#2f855a", "Power-LED sense (U2, R3)")),
    ("reset", ("#9a9a9a", "Reset, optional (U3, R4, R5)")),
    ("usb", ("#6b46c1", "USB pass-through, rev 2 (J3, J4, SW1)")),
    ("conn", ("#444444", "ATX connectors (J1, J2)")),
])


# ---------------------------------------------------------------- svg helpers
class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.items = []

    def add(self, s):
        self.items.append(s)

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=1.5, rx=0, dash=None, opacity=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' fill-opacity="{opacity}"' if opacity is not None else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}"{o} stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, pts, color=INK, sw=2, dash=None, opacity=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' stroke-opacity="{opacity}"' if opacity is not None else ""
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.add(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{sw}" '
                 f'stroke-linecap="round" stroke-linejoin="round"{d}{o}/>')

    def poly(self, pts, fill, stroke=None, sw=1):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.add(f'<polygon points="{p}" fill="{fill}"{s}/>')

    def circle(self, x, y, r, fill=INK, stroke="none", sw=1.5):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=13, color=INK, anchor="start", weight="normal", italic=False):
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
                 f'text-anchor="{anchor}" font-weight="{weight}"{st}>{s}</text>')

    def arrow(self, x0, y0, x1, y1, color=INK, sw=2, head=8):
        self.line([(x0, y0), (x1, y1)], color, sw)
        a = math.atan2(y1 - y0, x1 - x0)
        p1 = (x1 - head * math.cos(a - 0.45), y1 - head * math.sin(a - 0.45))
        p2 = (x1 - head * math.cos(a + 0.45), y1 - head * math.sin(a + 0.45))
        self.poly([(x1, y1), p1, p2], color)

    def save(self, name):
        path = os.path.join(HERE, name)
        body = "\n  ".join(self.items)
        with open(path, "w") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                    f'width="{self.w}" height="{self.h}" font-family="{FONT}">\n'
                    f'  <title>{self.title}</title>\n'
                    f'  <rect x="0" y="0" width="{self.w}" height="{self.h}" fill="#ffffff"/>\n'
                    f'  {body}\n</svg>\n')
        print("wrote", os.path.relpath(path, REPO))


# ---------------------------------------------------------- schematic glyphs
def resistor_h(s, x, y, color, label=None, dash=None):
    s.rect(x - 25, y - 8, 50, 16, fill="#ffffff", stroke=color, sw=2, dash=dash)
    if label:
        s.text(x, y - 14, label, 12, color if color == OPT else INK, "middle")


def resistor_v(s, x, y, color, label=None, dash=None):
    s.rect(x - 8, y, 16, 40, fill="#ffffff", stroke=color, sw=2, dash=dash)
    if label:
        s.text(x + 14, y + 25, label, 12, color if color == OPT else INK)


def ground(s, x, y, color):
    s.line([(x, y - 8), (x, y)], color)
    s.line([(x - 10, y), (x + 10, y)], color)
    s.line([(x - 6, y + 4), (x + 6, y + 4)], color)
    s.line([(x - 2, y + 8), (x + 2, y + 8)], color)


def led_down(s, x, ytop, color):
    s.poly([(x - 12, ytop), (x + 12, ytop), (x, ytop + 18)], color)
    s.line([(x - 12, ytop + 18), (x + 12, ytop + 18)], color)


def transistor(s, xb, c, color, out):
    """Phototransistor with base bar at xb; collector/emitter leave towards out=+1 (right) or -1 (left).
    Returns (collector_x, emitter_x) of the vertical leads."""
    xl = xb + 15 * out
    s.line([(xb, c - 16), (xb, c + 16)], color, 3)
    s.line([(xb, c - 8), (xl, c - 18), (xl, c - 30)], color)
    s.line([(xb, c + 8), (xl, c + 18)], color)
    a = math.atan2(10, 15 * out)
    hx, hy = xl, c + 18
    s.poly([(hx, hy), (hx - 8 * math.cos(a - 0.5), hy - 8 * math.sin(a - 0.5)),
            (hx - 8 * math.cos(a + 0.5), hy - 8 * math.sin(a + 0.5))], color)
    return xl


def light(s, x0, x1, ys):
    for y in ys:
        s.arrow(x0, y, x1, y, LIGHT, 1.8, 7)


def opto_box(s, c, ref, dash=None, color=INK):
    s.rect(410, c - 50, 180, 100, fill="#ffffff", stroke=color, sw=1.5, rx=5, dash=dash)
    s.text(500, c - 34, ref, 13, color, "middle", "bold")


def connector(s, x, y0, y1, side, title, sub, pins, color):
    """pins: list of (y, label, colour). side='left' -> pins on the right edge."""
    s.rect(x, y0, 80, y1 - y0, fill="#ffffff", stroke=color, sw=1.5, rx=4)
    s.text(x + 40, y0 - 20, title, 14, color, "middle", "bold")
    s.text(x + 40, y0 - 6, sub, 11, MUTED, "middle")
    for y, lab, col in pins:
        if side == "left":
            s.text(x + 72, y + 4, lab, 12, col, "end", "bold")
            s.circle(x + 80, y, 3.5, col)
        else:
            s.text(x + 8, y + 4, lab, 12, col, "start", "bold")
            s.circle(x, y, 3.5, col)


# ------------------------------------------------------------- 1. circuit
def drive_channel(s, c, refs, kcol, tcol, dash=None):
    r1, r2, u = refs
    ky = c - 30
    s.line([(120, ky), (180, ky)], kcol, dash=dash)
    s.circle(180, ky, 3.5, kcol)
    s.line([(180, ky), (235, ky)], kcol, dash=dash)
    resistor_h(s, 260, ky, kcol, f"{r1}  390 Ω", dash)
    s.line([(285, ky), (450, ky), (450, c - 14)], kcol, dash=dash)
    s.line([(180, ky), (180, c - 10)], kcol, dash=dash)
    resistor_v(s, 180, c - 10, kcol, f"{r2}  10 kΩ", dash)
    s.line([(180, c + 30), (180, c + 58)], kcol, dash=dash)
    ground(s, 180, c + 66, kcol)
    opto_box(s, c, f"{u}  PC817", dash, INK if kcol != OPT else OPT)
    led_down(s, 450, c - 14, kcol)
    s.line([(450, c + 4), (450, c + 58)], kcol, dash=dash)
    ground(s, 450, c + 66, kcol)
    light(s, 468, 530, (c - 10, c + 2))
    xl = transistor(s, 545, c, tcol, +1)
    s.line([(xl, c - 30), (880, c - 30)], tcol, dash=dash)
    s.line([(xl, c + 18), (xl, c + 30), (880, c + 30)], tcol, dash=dash)


def circuit():
    A, B, C = 180, 365, 550          # row centres
    BOT = C + 90                      # bottom of the two side panels
    U0 = BOT + 20                     # top of the USB band
    s = Svg(1000, U0 + 245, "kvm-opto-harness circuit: all channels")
    s.rect(20, 70, 470, BOT - 70, fill=KVM_BG, rx=6)
    s.rect(510, 70, 470, BOT - 70, fill=TGT_BG, rx=6)
    s.text(255, 38, "KVM side", 17, KVM, "middle", "bold")
    s.text(255, 58, "ESP32-P4, 3.3 V logic", 12, KVM, "middle")
    s.text(745, 38, "Target side", 17, TGT, "middle", "bold")
    s.text(745, 58, "front-panel header, floating", 12, TGT, "middle")
    s.line([(500, 72), (500, BOT - 2)], MUTED, 1.5, "7 5")
    s.text(500, BOT + 14, "isolation gap: only light crosses (5 mm clear on the PCB)", 11, MUTED, "middle")

    GY = (A + B) / 2 - 10
    connector(s, 40, A - 55, C - 5, "left", "J1", "to the P4", [
        (A - 30, "PWR", KVM), (GY, "GND", KVM), (B - 30, "LED", KVM), (C - 30, "RST", OPT)], KVM)
    connector(s, 880, A - 55, C + 55, "right", "J2", "to the target", [
        (A - 30, "PWR_SW+", TGT), (A + 30, "PWR_SW−", TGT), (B - 30, "PLED+", TGT),
        (B + 30, "PLED−", TGT), (C - 30, "RST_SW+", OPT), (C + 30, "RST_SW−", OPT)], TGT)
    s.line([(120, GY), (140, GY), (140, GY + 10)], KVM)
    ground(s, 140, GY + 18, KVM)

    # power button
    s.text(165, A - 70, "Power button  ·  P4 → target", 14, KVM, weight="bold")
    drive_channel(s, A, ("R1", "R2", "U1"), KVM, TGT)
    s.text(300, A - 6, "GPIO high = press", 11, KVM)
    s.text(205, A + 52, "R2 holds it released", 10, MUTED)
    s.text(205, A + 64, "while the P4 boots", 10, MUTED)
    s.text(605, A - 38, "collector → the pin that idles high", 11, TGT)

    # power-LED sense
    s.text(165, B - 70, "Power-LED sense  ·  target → P4", 14, KVM, weight="bold")
    opto_box(s, B, "U2  PC817")
    xl = transistor(s, 455, B, KVM, -1)
    s.line([(xl, B - 30), (120, B - 30)], KVM)
    s.line([(xl, B + 18), (xl, B + 58)], KVM)
    ground(s, xl, B + 66, KVM)
    s.text(160, B - 38, "reads low when the target is on", 11, KVM)
    s.text(160, B - 14, "(P4 internal pull-up, nothing on the board)", 10, MUTED)
    s.line([(880, B - 30), (775, B - 30)], TGT)
    resistor_h(s, 750, B - 30, TGT, "R3  390 Ω")
    s.line([(725, B - 30), (555, B - 30), (555, B - 14)], TGT)
    led_down(s, 555, B - 14, TGT)
    s.line([(555, B + 4), (555, B + 30), (880, B + 30)], TGT)
    light(s, 535, 473, (B - 10, B + 2))
    s.text(605, B - 38, "anode → rail side", 11, TGT)

    # reset (optional)
    s.text(165, C - 70, "Reset  ·  optional, not fitted by default", 14, OPT, weight="bold")
    drive_channel(s, C, ("R4", "R5", "U3"), OPT, OPT, dash="6 4")

    # USB band
    s.rect(20, U0, 960, 195, fill=USB_BG, rx=6)
    s.text(40, U0 + 25, "USB pass-through  ·  rev 2 only", 14, USB, weight="bold")
    s.text(40, U0 + 43, "Not isolated: D−, D+ and G run straight through. G is not joined to the KVM ground on this board.",
           11, USB)
    V, DM, DP, G = U0 + 95, U0 + 125, U0 + 150, U0 + 175
    connector(s, 40, V - 15, G + 12, "left", "", "", [(V, "V", USB), (DM, "D−", USB), (DP, "D+", USB), (G, "G", USB)], USB)
    connector(s, 880, V - 15, G + 12, "right", "", "", [(V, "V", USB), (DM, "D−", USB), (DP, "D+", USB), (G, "G", USB)], USB)
    s.text(40, V - 24, "J3  from the P4's 4-pin USB header", 12, USB, "start", "bold")
    s.text(960, V - 24, "J4  USB-C breakout to the target", 12, USB, "end", "bold")
    for y in (DM, DP, G):
        s.line([(120, y), (880, y)], USB)
    s.line([(120, V), (470, V)], USB)
    s.circle(470, V, 4, "#ffffff", USB, 2)
    s.circle(530, V - 14, 4, "#ffffff", USB, 2)
    s.circle(530, V + 14, 4, "#ffffff", USB, 2)
    s.line([(473, V + 1), (526, V + 12)], USB, 2.5)
    s.line([(534, V - 14), (560, V - 14), (560, V), (880, V)], USB)
    s.text(540, V - 22, "ON: target powers the KVM", 10, USB)
    s.text(540, V + 18, "OFF (as shipped)", 10, USB)
    s.text(460, V - 10, "SW1", 12, USB, "end", "bold")

    s.text(500, U0 + 225, "Grey dashed = optional parts.   ⏚ = KVM ground (J1 GND).   "
           "J2 pin numbers differ between rev 1 and rev 2: see each revision's README.", 11, MUTED, "middle")
    s.save("circuit.svg")


# -------------------------------------------------------------- 2. system
def box(s, x, y, w, h, title, sub=None, color=INK, fill="#ffffff", dash=None):
    s.rect(x, y, w, h, fill=fill, stroke=color, sw=1.8, rx=6, dash=dash)
    ty = y + h / 2 + (0 if sub else 5)
    s.text(x + w / 2, ty, title, 14, color, "middle", "bold")
    if sub:
        for i, line in enumerate(sub.split("\n")):
            s.text(x + w / 2, ty + 17 + 15 * i, line, 11, MUTED, "middle")


def label_on(s, x, y, txt, color, anchor="middle", size=11):
    w = 5.9 * len(txt) * size / 11 + 8
    x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
    s.rect(x0, y - 12, w, 17, fill="#ffffff", rx=3)
    s.text(x0 + w / 2, y + 1, txt, size, color, "middle")


def system():
    s = Svg(1060, 530, "Where the harness sits in an ESP-KVM build")
    # groups
    s.rect(200, 50, 420, 390, fill=KVM_BG, rx=8)
    s.text(410, 78, "ESP-KVM stack", 16, KVM, "middle", "bold")
    s.rect(760, 50, 280, 390, fill=TGT_BG, rx=8)
    s.text(900, 78, "Target PC", 16, TGT, "middle", "bold")

    box(s, 20, 200, 130, 80, "Browser", "on your network", MUTED)
    box(s, 230, 150, 160, 220, "ESP32-P4 board", "Waveshare P4-ETH,\nP4-WIFI6 or\nP4-WIFI6-POE-ETH", KVM)
    box(s, 440, 105, 150, 80, "HDMI-to-CSI", "TC358743 adapter", KVM)
    s.rect(440, 230, 150, 180, fill="#ffffff", stroke=INK, sw=2.2, rx=6)
    s.text(515, 262, "kvm-opto-harness", 14, INK, "middle", "bold")
    s.text(515, 279, "stacks under the", 11, MUTED, "middle")
    s.text(515, 293, "adapter (rev 2)", 11, MUTED, "middle")
    s.line([(515, 305), (515, 395)], MUTED, 1.2, "5 4")
    s.text(515, 404, "isolation gap", 10, MUTED, "middle")
    for y, l, r in ((330, "J1", "J2"), (375, "J3", "J4")):
        s.text(452, y + 4, l, 12, KVM if l == "J1" else USB, weight="bold")
        s.text(578, y + 4, r, 12, TGT if r == "J2" else USB, "end", weight="bold")

    box(s, 790, 105, 220, 60, "HDMI out", None, TGT)
    box(s, 790, 215, 220, 90, "Front-panel header", "PWR_SW, PLED, RESET_SW", TGT)
    box(s, 790, 350, 220, 60, "USB port", None, TGT)

    # links
    s.line([(150, 240), (230, 240)], MUTED, 2)
    label_on(s, 190, 228, "Ethernet / Wi-Fi", MUTED)
    s.line([(790, 135), (590, 135)], TGT, 2.5)
    label_on(s, 690, 127, "HDMI cable", TGT)
    s.line([(440, 160), (390, 160)], KVM, 2.5)
    label_on(s, 415, 150, "CSI", KVM, size=10)
    s.line([(390, 330), (440, 330)], KVM, 2.5)
    label_on(s, 415, 320, "ATX", KVM, size=10)
    s.line([(390, 360), (415, 360), (415, 375), (440, 375)], USB, 2.5)
    label_on(s, 412, 352, "USB", USB, size=10)
    s.line([(590, 330), (700, 330), (700, 260), (790, 260)], TGT, 2.5)
    label_on(s, 700, 300, "Y-cable", TGT)
    s.line([(590, 375), (790, 375)], USB, 2.5)
    label_on(s, 690, 368, "USB cable", USB)
    # POE-ETH alternative
    s.line([(310, 370), (310, 465), (900, 465), (900, 410)], USB, 2, "7 5")
    s.text(605, 486, "or: the P4-WIFI6-POE-ETH's own USB-A port straight to the target, harness USB section left empty",
           11, USB, "middle")
    s.text(530, 510, "J1 to J2 is the only path that matters for power control; the USB section is optional.",
           11, MUTED, "middle")
    s.save("system.svg")


# --------------------------------------------------------------- 3. cable
def dupont(s, x, y, color, dash=None):
    s.rect(x, y - 15, 34, 30, fill="#ffffff", stroke=color, sw=1.8, rx=3, dash=dash)
    s.circle(x + 12, y - 6, 2.4, color)
    s.circle(x + 12, y + 6, 2.4, color)
    s.text(x + 22, y - 2, "+", 10, color)
    s.text(x + 22, y + 10, "−", 10, color)


def pair_band(s, pts, color, dash=None):
    """A two-conductor cable: thick band with a thin white core line."""
    s.line(pts, color, 9, dash)
    s.line(pts, "#ffffff", 1.6, dash)


def cable():
    s = Svg(980, 560, "J2 Y-cable to the front-panel header")
    s.text(40, 34, "The J2 lead", 16, INK, weight="bold")
    s.text(40, 54, "One PicoBlade plug, three 2-wire pairs, and each pair splits into two 2.54 mm legs.", 12, MUTED)
    pairs = [("PWR_SW", 140, TGT, None, "case power-button plug"),
             ("PLED", 290, TGT, None, "case power-LED plug"),
             ("RESET_SW", 440, OPT, "6 4", "case reset-button plug")]
    s.rect(40, 95, 90, 390, fill="#ffffff", stroke=TGT, sw=1.8, rx=4)
    s.text(85, 88, "J2 plug", 13, TGT, "middle", "bold")
    s.text(85, 503, "PicoBlade 1×6", 11, MUTED, "middle")
    for name, y, col, dash, case in pairs:
        for k, sign in ((-1, "+"), (1, "−")):
            s.text(120, y + 7 * k + 4, f"{name}{sign}", 10, col, "end", "bold")
        s.circle(130, y, 4, col)
        pair_band(s, [(134, y), (430, y)], col, dash)
        pair_band(s, [(430, y), (500, y - 45), (640, y - 45)], col, dash)
        pair_band(s, [(430, y), (500, y + 45), (640, y + 45)], col, dash)
        s.circle(430, y, 6, col)
        s.text(280, y - 12, name + ("  (only if the reset channel is fitted)" if dash else ""), 12, col, "middle", "bold")
        dupont(s, 640, y - 45, col, dash)
        dupont(s, 640, y + 45, col, dash)
        s.text(690, y - 41, "leg A  →  motherboard front-panel header", 12, col, weight="bold")
        s.text(690, y + 49, f"leg B  ←  {case}", 12, col, weight="bold")
    s.text(40, 535, "Legs A and B are wired pin for pin, so the harness sits in parallel with the case's own button and LED. "
           "Keep + and − the same way round on both legs.", 11, MUTED)
    s.save("cable.svg")


# ----------------------------------------------------------- 4. board maps
NETLAB = {
    "/PWR_DRV": "PWR", "GND": "GND", "/LED_SENSE": "LED", "/RST_DRV": "RST",
    "/PWR_SW+": "PWR_SW+", "/PWR_SW-": "PWR_SW−", "/PLED+": "PLED+", "/PLED-": "PLED−",
    "/RST_SW+": "RST_SW+", "/RST_SW-": "RST_SW−",
    "/USB_V_KVM": "V", "/USB_V_TGT": "V", "/USB_D-": "D−", "/USB_D+": "D+", "/USB_GND": "G",
}
GROUP = {"U1": "power", "R1": "power", "R2": "power", "U2": "sense", "R3": "sense",
         "U3": "reset", "R4": "reset", "R5": "reset", "J3": "usb", "J4": "usb", "SW1": "usb",
         "J1": "conn", "J2": "conn"}
NETGROUP = {"/PWR_DRV": "power", "/PWR_A": "power", "/PWR_SW+": "power", "/PWR_SW-": "power",
            "/LED_SENSE": "sense", "/PLED_A": "sense", "/PLED+": "sense", "/PLED-": "sense",
            "/RST_DRV": "reset", "/RST_A": "reset", "/RST_SW+": "reset", "/RST_SW-": "reset"}


def board_map(rev, scale):
    try:
        import pcbnew
    except ImportError:
        print("skip board maps: KiCad's pcbnew Python module is not available")
        return
    b = pcbnew.LoadBoard(os.path.join(REPO, rev, "atx-opto.kicad_pcb"))
    mm = pcbnew.ToMM
    bb = b.GetBoardEdgesBoundingBox()
    bx, by, bw, bh = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetWidth()), mm(bb.GetHeight())
    ML, MR, MT = 120, 140, 70
    W = int(ML + bw * scale + MR)
    H = int(MT + bh * scale + 150)

    def P(x, y):
        return ML + (x - bx) * scale, MT + (y - by) * scale

    s = Svg(W, H, f"{rev} board map: which footprints belong to which channel")
    s.text(ML, 30, f"{rev.replace('rev', 'Rev ')} board map", 16, INK, weight="bold")
    s.text(ML, 50, f"{bw:.0f} × {bh:.0f} mm, top view, drawn from the KiCad board. "
           "Solder only the groups you need.", 12, MUTED)
    x0, y0 = P(bx, by)
    s.rect(x0, y0, bw * scale, bh * scale, fill="#f7f7f2", stroke=INK, sw=2, rx=3 * scale)

    # tracks, faint, coloured by channel
    for t in b.GetTracks():
        g = NETGROUP.get(t.GetNetname())
        if g is None and t.GetNetname().startswith("/USB"):
            g = "usb"
        col = CH[g][0] if g else "#777777"
        a, e = t.GetStart(), t.GetEnd()
        s.line([P(mm(a.x), mm(a.y)), P(mm(e.x), mm(e.y))], col, max(1.5, mm(t.GetWidth()) * scale * 0.8), opacity=0.35)

    # isolation gap between the opto pin rows
    u1 = b.FindFootprintByReference("U1")
    xs = sorted(mm(p.GetPosition().x) for p in u1.Pads())
    gx = (xs[0] + xs[-1]) / 2
    oy = []
    for r in ("U1", "U2", "U3"):
        f = b.FindFootprintByReference(r)
        oy += [mm(p.GetPosition().y) for p in f.Pads()]
    _, gy0 = P(gx, min(oy) - 3.2)
    gxp, gy1 = P(gx, max(oy) + 3.2)
    s.line([(gxp, gy0), (gxp, gy1)], MUTED, 1.6, "6 4")
    s.text(gxp, gy1 + 15, "isolation gap", 11, MUTED, "middle")

    cx_board = bx + bw / 2
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        pads = list(fp.Pads())
        if ref.startswith("H"):
            p = fp.GetPosition()
            hx, hy = P(mm(p.x), mm(p.y))
            s.circle(hx, hy, 1.35 * scale, "#ffffff", INK, 1.5)
            continue
        g = GROUP.get(ref, "conn")
        col = CH[g][0]
        px = [mm(p.GetPosition().x) for p in pads]
        py = [mm(p.GetPosition().y) for p in pads]
        pad = 1.4
        X0, Y0 = P(min(px) - pad, min(py) - pad)
        X1, Y1 = P(max(px) + pad, max(py) + pad)
        dash = "5 3" if g == "reset" else None
        s.rect(X0, Y0, X1 - X0, Y1 - Y0, fill=col, stroke=col, sw=1.8, rx=4, opacity=0.18, dash=dash)
        for p in pads:
            q = p.GetPosition()
            qx, qy = P(mm(q.x), mm(q.y))
            s.circle(qx, qy, max(2.5, 0.45 * scale), col if p.GetNumber() else "#bbbbbb")
        # ref label inside / beside the group
        lx, ly = (X0 + X1) / 2, (Y0 + Y1) / 2 + 4
        if ref.startswith("U"):
            lx = X0 + (X1 - X0) * 0.3
        if ref.startswith(("J", "SW")):
            ly = Y0 - 6 if ref != "J2" else Y1 + 16
        s.text(lx, ly, ref, 12, col, "middle", "bold")
        # signal labels for connectors, outside the board edge
        if ref.startswith("J"):
            left = sum(px) / len(px) < cx_board
            seen = set()
            for p in sorted(pads, key=lambda p: p.GetPosition().y):
                net = p.GetNetname()
                lab = NETLAB.get(net)
                if not lab or not p.GetNumber():
                    continue
                q = p.GetPosition()
                qx, qy = P(mm(q.x), mm(q.y))
                if (lab, round(qy)) in seen:
                    continue
                seen.add((lab, round(qy)))
                lc = OPT if net.startswith("/RST") else col
                if left:
                    s.line([(x0 - 4, qy), (qx - 6, qy)], lc, 0.8, "2 2")
                    s.text(x0 - 8, qy + 4, lab, 11, lc, "end", "bold")
                else:
                    s.line([(qx + 6, qy), (x0 + bw * scale + 4, qy)], lc, 0.8, "2 2")
                    s.text(x0 + bw * scale + 8, qy + 4, lab + ("  (J4)" if ref == "J4" else ""), 11, lc, "start", "bold")
    # legend
    ly = y0 + bh * scale + 45
    lx = ML
    for i, (k, (col, name)) in enumerate(CH.items()):
        if rev == "rev1" and k == "usb":
            continue
        s.rect(lx, ly - 11, 16, 14, fill=col, stroke=col, opacity=0.3, rx=2, dash="4 2" if k == "reset" else None)
        s.text(lx + 22, ly, name, 12, INK)
        ly += 20
    s.save(f"board-map-{rev}.svg")


# ----------------------------------------------------- 5. decision record
WHO = OrderedDict([
    ("H", ("#1f4e79", "Human decided")),
    ("H<-AI", ("#5b8fc7", "Human chose, from AI options or facts")),
    ("AI->H", ("#9bbf6a", "AI proposed, human accepted")),
    ("AI", ("#d08a3a", "AI decided, not explicitly reviewed")),
    ("?", ("#c4c4c4", "Unknown (earlier sessions)")),
])


def stacked_bar(s, x, y, w, h, counts, total, show_numbers=True):
    cx = x
    for k, (col, _) in WHO.items():
        n = counts.get(k, 0)
        if not n:
            continue
        ww = w * n / total
        s.rect(cx, y, ww, h, fill=col)
        if show_numbers and ww > 18:
            s.text(cx + ww / 2, y + h / 2 + 4, str(n), 12, "#ffffff", "middle", "bold")
        cx += ww


def decisions():
    rows = list(csv.DictReader(open(os.path.join(REPO, "docs", "human-ai-decisions.csv"))))
    opens = list(csv.DictReader(open(os.path.join(REPO, "docs", "human-ai-open.csv"))))
    total = Counter(r["who"] for r in rows)
    n = len(rows)
    phases = list(OrderedDict.fromkeys(r["phase"] for r in rows))

    # chart 1: overall + per phase
    s = Svg(900, 120 + 46 * len(phases) + 110, "Human / AI decisions, overall and by phase")
    s.text(30, 32, "Who made each design decision", 16, INK, weight="bold")
    s.text(30, 52, f"{n} decisions, one row each in the table below. Bar length = count.", 12, MUTED)
    maxn = n
    BX, BW = 170, 680
    y = 80
    s.text(160, y + 21, "All", 14, INK, "end", "bold")
    stacked_bar(s, BX, y, BW, 30, total, maxn)
    y += 56
    perph = {}
    for ph in phases:
        c = Counter(r["who"] for r in rows if r["phase"] == ph)
        perph[ph] = c
        m = sum(c.values())
        s.text(160, y + 17, f"{ph}", 13, INK, "end")
        s.text(160, y + 31, f"{m} decisions", 10, MUTED, "end")
        stacked_bar(s, BX, y, BW * m / maxn, 26, c, m)
        y += 46
    y += 10
    lx = 30
    for k, (col, name) in WHO.items():
        s.rect(lx, y, 14, 14, fill=col, rx=2)
        s.text(lx + 20, y + 12, name, 12, INK)
        lx += 34 + 6.3 * len(name)
        if lx > 600:
            lx = 30
            y += 24
    s.h = int(y + 40)
    s.save("decisions-by-phase.svg")

    # chart 2: timeline, one square per decision in table order
    SQ, GAP = 16, 3
    t = Svg(940, 122, "Decisions in order, coloured by who made them")
    t.text(30, 30, "Decisions in order", 16, INK, weight="bold")
    t.text(30, 50, "One square per row of the table, left to right. Numbers match the # column. Colours as in the chart above.", 12, MUTED)
    x, y = 30, 80
    prev = None
    for i, r in enumerate(rows, 1):
        if r["phase"] != prev:
            if prev is not None:
                x += 14
            t.text(x, y - 8, r["phase"], 11, MUTED, weight="bold")
            prev = r["phase"]
        t.rect(x, y, SQ, SQ, fill=WHO[r["who"]][0], rx=2)
        if i == 1 or i % 5 == 0:
            t.text(x + SQ / 2, y + SQ + 13, str(i), 9, MUTED, "middle")
        x += SQ + GAP
    t.w = int(x + 30)
    t.save("decisions-timeline.svg")

    known = n - total.get("?", 0)
    hum = total.get("H", 0) + total.get("H<-AI", 0)

    # markdown
    def row(i, r):
        note = r["note"].replace("|", "/")
        return f"| {i} | {r['phase']} | {r['decision']} | `{r['who']}` | {note} |"

    lines = [
        "# Human / AI decision record",
        "",
        "This board was designed by a person (the repository owner) working with an AI assistant "
        "(Anthropic's Claude) over several sessions. This page records which decisions came from whom, so a "
        "reviewer can tell a requirement the owner set from a detail the AI chose, and push hardest on the second kind.",
        "",
        "![Who made each design decision, overall and by phase](docs/img/decisions-by-phase.svg)",
        "",
        "![Decisions in order, coloured by who made them](docs/img/decisions-timeline.svg)",
        "",
        f"Of the {known} decisions whose origin is recorded, the human made {hum} "
        f"({100 * hum / known:.0f} %, including {total.get('H<-AI', 0)} chosen from options the AI laid out), "
        f"{total.get('AI->H', 0)} came from the AI and {'was' if total.get('AI->H', 0) == 1 else 'were'} explicitly accepted, and the AI made {total.get('AI', 0)} "
        f"({100 * total.get('AI', 0) / known:.0f} %) without explicit review. {total.get('?', 0)} early decisions "
        "are not attributable.",
        "",
        "Reading the chart: **scope and publication were set by the human; the AI's share is concentrated in rev 2, "
        "where it did the layout.** In rev 3 VB the owner directed the layout line by line in review, so most "
        "rev 3 decisions are his. The orange segments are where independent review is most useful.",
        "",
        "## Categories",
        "",
        "| Code | Meaning |",
        "|---|---|",
        "| `H` | The human set it: a requirement, a choice, or a correction |",
        "| `H<-AI` | The human chose, from options or facts the AI supplied |",
        "| `AI->H` | The AI proposed it and the human explicitly agreed |",
        "| `AI` | The AI decided while implementing, and the human did not explicitly review it |",
        "| `?` | Made in an earlier session whose notes do not say who proposed it |",
        "",
        "## Decisions",
        "",
        "| # | Phase | Decision | Who | Note |",
        "|---|---|---|---|---|",
    ] + [row(i, r) for i, r in enumerate(rows, 1)] + [
        "",
        "## Open, not yet decided",
        "",
        "| Item | Status |",
        "|---|---|",
    ] + [f"| {o['item']} | {o['status']} |" for o in opens] + [
        "",
        "## How this record was made",
        "",
        "- Compiled by the AI at the owner's request, from the conversation that produced rev 2 and the publication, "
        "and from summary notes of earlier sessions. Rev 1 entries are the least certain; anything unclear is marked "
        "`?` rather than guessed.",
        "- One row per decision that shaped the design or the docs. Mechanical steps (re-running DRC, re-exporting "
        "files) are not counted. The weighting is by count, not importance.",
        "- The data lives in `docs/human-ai-decisions.csv`; this page and the charts are generated from it by "
        "`docs/img/make_diagrams.py`. Edit the CSV, then re-run the script.",
        "- The owner can correct any row. If you contribute, add your decisions with your handle in the `who` column.",
        "",
    ]
    with open(os.path.join(REPO, "HUMAN-AI-DECISIONS.md"), "w") as f:
        f.write("\n".join(lines))
    print("wrote HUMAN-AI-DECISIONS.md")


if __name__ == "__main__":
    circuit()
    system()
    cable()
    board_map("rev2", 19)
    board_map("rev1", 15)
    decisions()
