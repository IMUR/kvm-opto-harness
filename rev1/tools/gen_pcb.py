#!/usr/bin/env python3
"""Generate atx-opto.kicad_pcb from the schematic netlist plus an explicit placement.

All coordinates below are board-local millimetres (origin = top-left board corner,
x right, y down) on a 1.27 mm grid.  Net names come from the schematic export, so
the board cannot drift from the schematic.
"""
import os, sys, uuid, math
import pcbnew
from pcbnew import FromMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from netcheck import parse  # noqa: E402

PROJ = os.path.join(HERE, "..")
OUT = os.path.join(PROJ, "atx-opto.kicad_pcb")
NETLIST = os.path.join(PROJ, "build", "sch.net")
FPDIR = "/usr/share/kicad/footprints"
NS = uuid.UUID("6f1d0c1e-7a57-4c2b-9d0e-a7c0b0a7a001")   # same namespace as gen_sch.py

OX, OY = 101.6, 76.2          # where the board sits on the page
W, H = 57.15, 40.64           # 2.25 in x 1.60 in
RC = 3.5                      # corner radius, concentric with the mounting holes
TRK = 0.5

# column positions
X_J1 = 6.0                    # PicoBlade 1x4 axis (pins run down the left edge)
X_RL, X_RR = 12.7, 20.32      # axial resistor pads, KVM side (1/8 W, 7.62 mm pitch)
X_UL, X_UR = 24.13, 31.75     # opto pin columns; the barrier lies between them
X_BAR = (X_UL + X_UR) / 2     # 27.94
X_R3 = X_UR + 3.81            # 35.56
X_H = 49.53                   # PicoBlade 1x6 axis (pins run down the right edge)
PB = 1.25                     # PicoBlade pitch
ZONE_X = 25.87                # right edge of the KVM ground pour
CY = {"PWR": 10.16, "LED": 20.32, "RST": 30.48}   # channel centre lines


def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


board = pcbnew.BOARD()
bds = board.GetDesignSettings()
bds.SetCopperLayerCount(2)
bds.SetBoardThickness(FromMM(1.6))

# ------------------------------------------------------------------ nets
pin2net = {}
for name, pins in parse(NETLIST).items():
    for p in pins:
        pin2net[p] = name
nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


# ------------------------------------------------------------------ footprints
LIB = {
    "R": ("Resistor_THT", "R_Axial_DIN0204_L3.6mm_D1.6mm_P7.62mm_Horizontal"),
    "U": ("Package_DIP", "DIP-4_W7.62mm"),
    "J1": ("Connector_Molex", "Molex_PicoBlade_53047-0410_1x04_P1.25mm_Vertical"),
    "JM": ("Connector_Molex", "Molex_PicoBlade_53047-0610_1x06_P1.25mm_Vertical"),
    "H": ("MountingHole", "MountingHole_3.2mm_M3"),
}
fps = {}


def place(kind, ref, value, x, y, rot=0, dnp=False):
    lib, name = LIB[kind]
    fp = pcbnew.FootprintLoad(f"{FPDIR}/{lib}.pretty", name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    fp.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(NS, "sym-" + ref))))
    attrs = fp.GetAttributes()
    if dnp:
        attrs |= getattr(pcbnew, "FP_DNP", 0)   # footprint DNP flag exists from KiCad 8
    if kind == "H":
        attrs |= pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES
    fp.SetAttributes(attrs)
    for pad in fp.Pads():
        key = f"{ref}.{pad.GetNumber()}"
        if key in pin2net:
            pad.SetNet(net(pin2net[key]))
    board.Add(fp)
    fps[ref] = fp
    return fp


def fptext(item, x, y, size=0.8, thick=0.13, ang=0, layer=pcbnew.F_SilkS, visible=True):
    item.SetLayer(layer)
    item.SetVisible(visible)
    item.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    item.SetTextThickness(FromMM(thick))
    item.SetTextAngleDegrees(ang)
    item.SetKeepUpright(True)
    item.SetPosition(P(x, y))


def resistor(ref, val, x, y, rot=0, dnp=False, label="above"):
    """1/8 W axial, 7.62 mm pitch. Text sits clear of the 3.6 mm body: above or below it."""
    fp = place("R", ref, val, x, y, rot, dnp)
    if rot == 0:
        cx = x + 3.81
        ty = y - 1.8 if label == "above" else y + 1.8
        fptext(fp.Reference(), cx - 1.5, ty, 0.8)
        fptext(fp.Value(), cx + 1.3, ty, 0.8)
    else:             # vertical R3: one line above the top pad
        fptext(fp.Reference(), x - 1.3, y - 2.4, 0.8, ang=90)
        fptext(fp.Value(), x + 1.5, y - 2.4, 0.8, ang=90)
    return fp


def opto(ref, cy, flipped=False, dnp=False):
    """flipped=False: LED (pins 1,2) on the KVM side.  flipped=True: on the target side."""
    if flipped:
        fp = place("U", ref, "PC817", X_UR, cy + 1.27, 180, dnp)
    else:
        fp = place("U", ref, "PC817", X_UL, cy - 1.27, 0, dnp)
    fptext(fp.Reference(), X_BAR, cy - 0.75, 0.8)
    fptext(fp.Value(), X_BAR, cy + 0.75, 0.8)
    return fp


J1Y = {"PWR": 19.09, "GND": 20.34, "LED": 21.59, "RST": 22.84}      # 1.25 mm pitch, LED lined up with U2.4
j1 = place("J1", "J1", "KVM", X_J1, J1Y["PWR"], rot=270)
fptext(j1.Reference(), X_J1 + 1.0, 15.2, 0.8, ang=90)
fptext(j1.Value(), X_J1 + 1.0, 26.6, 0.8, ang=90, layer=pcbnew.F_Fab)

# J2: one PicoBlade 1x6 to the motherboard side, pins 1..6 = PWR+ PWR- LED+ LED- RST+ RST-
J2Y = {k: CY["LED"] - 3.125 + PB * (k - 1) for k in range(1, 7)}       # centred on the LED lane
j2 = place("JM", "J2", "MOBO", X_H, J2Y[1], rot=270)
fptext(j2.Reference(), X_H, 27.6, 0.8, ang=90)
fptext(j2.Value(), X_H, 13.6, 0.8, ang=90, layer=pcbnew.F_Fab)

# channel 1 - power button
resistor("R1", "390", X_RL, CY["PWR"] - 2.54, label="above")
resistor("R2", "10k", X_RL, CY["PWR"] + 2.54, label="below")
opto("U1", CY["PWR"])
# channel 2 - power-LED sense (opto turned round)
opto("U2", CY["LED"], flipped=True)
resistor("R3", "390", X_R3, CY["LED"] - 3.81, rot=270)
# channel 3 - reset, footprints only
resistor("R4", "390", X_RL, CY["RST"] - 2.54, dnp=True, label="above")
resistor("R5", "10k", X_RL, CY["RST"] + 2.54, dnp=True, label="below")
opto("U3", CY["RST"], dnp=True)

HOLES = [(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)]
for i, (hx, hy) in enumerate(HOLES):
    h = place("H", f"H{i+1}", "M3", hx, hy)
    h.Reference().SetVisible(False)
    h.Value().SetVisible(False)

# ------------------------------------------------------------------ tracks (all on F.Cu)
def padpos(ref, num):
    for pad in fps[ref].Pads():
        if pad.GetNumber() == str(num):
            p = pad.GetPosition()
            return (round(pcbnew.ToMM(p.x) - OX, 4), round(pcbnew.ToMM(p.y) - OY, 4))
    raise KeyError((ref, num))


def route(netname, *pts):
    """pts are either (x, y) or ('REF', pad).  Named pads must belong to netname."""
    xy = []
    for p in pts:
        if isinstance(p[0], str):
            assert pin2net[f"{p[0]}.{p[1]}"] == netname, (netname, p, pin2net[f"{p[0]}.{p[1]}"])
            xy.append(padpos(*p))
        else:
            xy.append(p)
    for a, b in zip(xy, xy[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(FromMM(TRK))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(nets[netname])
        board.Add(t)


c1, c2, c3 = CY["PWR"], CY["LED"], CY["RST"]
# KVM side
route("/PWR_DRV", ("J1", 1), ("R2", 1), ("R1", 1))
route("/PWR_A", ("R1", 2), (X_UL - 1.27, c1 - 2.54), ("U1", 1))
route("/LED_SENSE", ("J1", 3), ("U2", 4))
route("/RST_DRV", ("J1", 4), ("R4", 1), ("R5", 1))
route("/RST_A", ("R4", 2), (X_UL - 1.27, c3 - 2.54), ("U3", 1))
# target side: each lane fans out at 45 degrees to its pair of J2 pins (1.25 mm pitch, tails 1.25 mm apart)
def fan(net, u, upin, jpin, bend_x):
    """opto pin -> horizontal to bend_x -> 45-degree run to the J2 pin's row -> horizontal into the pad."""
    x0, y0 = padpos(u, upin)
    x1, y1 = padpos("J2", jpin)
    d = abs(y1 - y0)
    route(net, (u, upin), (bend_x, y0), (bend_x + d, y1), ("J2", jpin))


fan("/PWR_SW+", "U1", 4, 1, 39.0)
fan("/PWR_SW-", "U1", 3, 2, 40.0)
fan("/RST_SW+", "U3", 4, 5, 40.0)
fan("/RST_SW-", "U3", 3, 6, 39.0)
# LED channel: R3 stands across both LED lanes and carries + over the - lane (small jogs onto pins 3 and 4)
yj3, yj4 = padpos("J2", 3)[1], padpos("J2", 4)[1]
route("/PLED+", ("J2", 3), (39.0 + (yj3 - (c2 - 1.27)), yj3), (39.0, c2 - 1.27), (X_R3 + 2.54, c2 - 1.27), ("R3", 1))
route("/PLED-", ("J2", 4), (40.5, yj4), (40.5 - (c2 + 1.27 - yj4), c2 + 1.27), (X_R3, c2 + 1.27),
      (X_R3 - 2.54, c2 - 1.27), ("U2", 2))
route("/PLED_A", ("R3", 2), (X_UR + 1.27, c2 + 1.27), ("U2", 1))

# ------------------------------------------------------------------ KVM-side ground pour (B.Cu)
z = pcbnew.ZONE(board)
z.SetLayer(pcbnew.B_Cu)
z.SetNet(nets["GND"])
z.SetZoneName("P4_GND")
o = z.Outline()
o.NewOutline()
for x, y in ((0, 0), (ZONE_X, 0), (ZONE_X, H), (0, H)):
    o.Append(FromMM(OX + x), FromMM(OY + y))
z.SetLocalClearance(FromMM(0.3))
z.SetMinThickness(FromMM(0.3))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
z.SetThermalReliefGap(FromMM(0.4))
z.SetThermalReliefSpokeWidth(FromMM(0.6))
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
board.Add(z)

# ------------------------------------------------------------------ outline
def seg(a, b, layer, width):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a))
    s.SetEnd(P(*b))
    s.SetLayer(layer)
    s.SetWidth(FromMM(width))
    board.Add(s)


def arc(c, a0, layer, width):
    """Quarter arc of radius RC about c, starting at angle a0 (deg, screen coords)."""
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    pt = lambda a: (c[0] + RC * math.cos(math.radians(a)), c[1] + RC * math.sin(math.radians(a)))
    s.SetArcGeometry(P(*pt(a0)), P(*pt(a0 + 45)), P(*pt(a0 + 90)))
    s.SetLayer(layer)
    s.SetWidth(FromMM(width))
    board.Add(s)


E = pcbnew.Edge_Cuts
seg((RC, 0), (W - RC, 0), E, 0.1)
seg((W, RC), (W, H - RC), E, 0.1)
seg((W - RC, H), (RC, H), E, 0.1)
seg((0, H - RC), (0, RC), E, 0.1)
arc((RC, RC), 180, E, 0.1)
arc((W - RC, RC), 270, E, 0.1)
arc((W - RC, H - RC), 0, E, 0.1)
arc((RC, H - RC), 90, E, 0.1)

# ------------------------------------------------------------------ silkscreen
def text(s, x, y, size=1.0, thick=0.15, just="c", layer=pcbnew.F_SilkS, ang=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(thick))
    t.SetHorizJustify({"l": pcbnew.GR_TEXT_H_ALIGN_LEFT, "c": pcbnew.GR_TEXT_H_ALIGN_CENTER,
                       "r": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
    t.SetTextAngleDegrees(ang)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    t.SetPosition(P(x, y))
    board.Add(t)


S = pcbnew.F_SilkS
# J1 pin names, outboard of the pins
for name, y in J1Y.items():
    text(name, X_J1 - 2.3, y, 0.9, just="r")
# channel names, KVM side
text("PWR BTN", (X_RL + X_RR) / 2, c1, 0.9)
text("LED SENSE", (X_RL + X_RR) / 2, c2 - 0.6, 1.0)
text("RST OPT", (X_RL + X_RR) / 2, c3, 0.9)
# J2 pin signs and pair names, right of the connector body
for k, sign in zip(range(1, 7), "+-+-+-"):
    text(sign, X_H + 3.4, J2Y[k], 1.0, 0.16)
for name, (a, b) in (("PWR", (1, 2)), ("LED", (3, 4)), ("RST", (5, 6))):
    text(name, X_H + 5.2, (J2Y[a] + J2Y[b]) / 2, 0.8, 0.12, ang=90)
text("TO MOBO", X_H + 0.5, 13.6, 0.9)
# side names and the barrier
text("KVM SIDE", (X_RL + X_RR) / 2, 3.0, 1.2, 0.18)
text("TARGET SIDE", 40.5, 3.0, 1.2, 0.18)
text("ATX OPTO rA", (X_RL + X_RR) / 2, H - 2.6, 1.0)
text("NO P4 GND HERE", 40.5, H - 2.6, 1.0)


def dashed(x, y0, y1, on=1.0, off=0.7):
    y = y0
    while y < y1 - 1e-6:
        seg((x, y), (x, min(y + on, y1)), S, 0.2)
        y += on + off


for y0, y1 in ((1.2, 5.9), (13.4, 16.1), (23.5, 26.2), (33.7, H - 1.2)):
    dashed(X_BAR, y0, y1)


def arrow(y, to_right):
    """Signal direction across the barrier, printed above each opto."""
    x0, x1 = (X_BAR - 1.7, X_BAR + 1.7) if to_right else (X_BAR + 1.7, X_BAR - 1.7)
    d = -0.7 if to_right else 0.7
    seg((x0, y), (x1, y), S, 0.2)
    seg((x1, y), (x1 + d, y - 0.5), S, 0.2)
    seg((x1, y), (x1 + d, y + 0.5), S, 0.2)


arrow(c1 - 3.3, True)     # P4 -> target
arrow(c2 - 3.3, False)    # target -> P4
arrow(c3 - 3.3, True)

# back silk: firmware default map, in the two strips that carry no pads
B = pcbnew.B_SilkS
text("ATX OPTO rA  2026-11", W / 2, 3.0, 1.0, layer=B)
text("PWR IO21  LED IO22  RST IO20", W / 2, H - 2.6, 0.9, layer=B)

# ------------------------------------------------------------------ title block, fill, save
tb = board.GetTitleBlock()
tb.SetTitle("ATX opto harness")
tb.SetRevision("A")
tb.SetDate("2026-11-27")
tb.SetComment(0, "KVM-to-ATX opto-isolated power button and power-LED sense")

bds.SetAuxOrigin(P(0, H))
bds.SetGridOrigin(P(0, 0))

# Fill on a reloaded copy: the filler needs the project-bound board that LoadBoard builds.
pcbnew.SaveBoard(OUT, board)          # also drops a default .kicad_pro beside it
import write_pro                       # noqa: E402
write_pro.patch(OUT.replace(".kicad_pcb", ".kicad_pro"))
board = pcbnew.LoadBoard(OUT)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(OUT, board)
print("wrote", os.path.abspath(OUT), "nets:", len(nets), "tracks:", len(board.GetTracks()))
