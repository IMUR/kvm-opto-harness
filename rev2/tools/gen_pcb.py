#!/usr/bin/env python3
"""Generate atx-opto.kicad_pcb (rev 2) from the schematic netlist plus an explicit placement.

Board-local millimetres, origin = top-left corner, x right, y down.  Net names come from
the schematic export, so the board cannot drift from the schematic.

Rev 2 is 45 x 30 mm with the HDMI-to-CSI board's three of its four holes (30 x 23 mm, 3.5 mm in), so the
two boards stack on standoffs.  KVM side = left, target side = right.  Right-angle PicoBlade
(53048) headers point out of the left and right edges; USB runs in a strip along the top.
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
W, H = 45.0, 30.0             # same outline as the HDMI-to-CSI board (HC100F)
RC = 3.0                      # corner radius
TRK = 0.4
HOLES = [(3.5, 3.5), (3.5, 26.5), (33.5, 26.5)]    # HC100F pattern minus the top-right hole (USB-C breakout is 12 mm wide)    # 30 x 23 mm, 3.5 mm in

XL, XR = 17.82, 25.44         # opto pin columns; the barrier lies between them (x = 24.13)
XBAR = (XL + XR) / 2
ZONE_X = XL + 1.8                 # right edge of the KVM ground pour (5.04 mm from the nearest target pad)
XJ_L, XJ_R = 4.5, 40.5        # PicoBlade pad rows (body flush with the board edge)
PB = 1.25
C1, C2, C3 = 10.8, 16.5, 23.255  # channel centre lines: power, LED sense, reset
JX4 = 33.7                     # USB-C breakout lies flat on J4: pads 2.1 mm in from its board edge, board 13.4 mm long -> edge flush with ours
RX = 12.5                     # resistor column (pad 1; pad 2 is 2.54 mm east)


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
    "R": ("Resistor_THT", "R_Axial_DIN0204_L3.6mm_D1.6mm_P2.54mm_Vertical"),
    "U": ("Package_DIP", "DIP-4_W7.62mm"),
    "J4P": ("Connector_Molex", "Molex_PicoBlade_53048-0410_1x04_P1.25mm_Horizontal"),
    "J6P": ("Connector_Molex", "Molex_PicoBlade_53048-0610_1x06_P1.25mm_Horizontal"),
    "HDR": ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"),
    "SW": ("atx-opto", "SW_Slide_SPDT_RA_SK12D07VG3"),
    "H": ("MountingHole", "MountingHole_2.7mm_M2.5"),
}
fps = {}


def place(kind, ref, value, x, y, rot=0, dnp=False):
    """x, y = pad 1 (every footprint used here has its origin on pad 1)."""
    lib, name = LIB[kind]
    libdir = os.path.join(PROJ, "footprints", "atx-opto.pretty") if lib == "atx-opto" else f"{FPDIR}/{lib}.pretty"
    fp = pcbnew.FootprintLoad(libdir, name)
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
        for g in list(fp.GraphicalItems()):          # the stock courtyard is far bigger than the screw head
            if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                fp.Remove(g)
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


def label_fp(fp, refxy=None, valxy=None, size=0.8, ref_layer=pcbnew.F_SilkS):
    """Reference on silk (or fab) at refxy; value always on fab."""
    if refxy:
        fptext(fp.Reference(), *refxy, size, layer=ref_layer)
    else:
        fp.Reference().SetVisible(False)
    fptext(fp.Value(), *(valxy or (fp.GetPosition().x / 1e6 - OX, fp.GetPosition().y / 1e6 - OY)),
           0.8, layer=pcbnew.F_Fab, visible=False)


def opto(ref, cy, flipped=False, dnp=False):
    """flipped=False: LED (pins 1,2) on the KVM (left) side.  flipped=True: on the target side."""
    if flipped:
        fp = place("U", ref, "PC817", XR, cy + 1.27, 180, dnp)
    else:
        fp = place("U", ref, "PC817", XL, cy - 1.27, 0, dnp)
    fptext(fp.Reference(), XBAR, cy - 0.65, 0.8)
    fptext(fp.Value(), XBAR, cy + 0.65, 0.8)
    return fp


def resistor(ref, val, x, y, rot=0, dnp=False, refxy=None):
    fp = place("R", ref, val, x, y, rot, dnp)
    label_fp(fp, refxy)
    fptext(fp.Value(), x + 1.27, y, 0.7, layer=pcbnew.F_Fab, visible=False)
    return fp


# connectors (right-angle PicoBlade; pads on x = XJ_L or XJ_R, body toward the edge)
j1 = place("J4P", "J1", "KVM", XJ_L, 15.27, rot=270)        # PWR GND LED RST, pin 1 at the top
j3 = place("J4P", "J3", "KVM USB", XJ_L, 7.4, rot=270)      # V D- D+ G, pin 1 at the top
j2 = place("J6P", "J2", "MOBO", XJ_R, 24.525, rot=90)        # pin 1 at the bottom, pin 6 (PWR+) at the top
j4 = place("HDR", "J4", "USB-C BREAKOUT", JX4, 5.9, rot=0)  # V D- D+ G, pin 1 at the top
for fp, xy in ((j1, (2.6, 22.2)), (j3, (2.6, 13.2)), (j2, (42.0, 14.0)), (j4, (38.5, 3.0))):
    label_fp(fp, xy, ref_layer=pcbnew.F_Fab)

# channel 1 - power button (KVM drives the LED, transistor closes the pair on the target)
resistor("R1", "390", RX, C1 - 1.27, refxy=(RX + 1.27, C1 - 3.2))
resistor("R2", "10k", RX, C1 + 1.27, refxy=(RX + 1.27, C1 + 3.2))
opto("U1", C1)
# channel 2 - power-LED sense (opto turned round: LED on the target side)
opto("U2", C2, flipped=True)
R3X = XR + 2.46 + 2.54
resistor("R3", "390", R3X, C2 + 1.27, rot=180, refxy=(27.2, 19.6))
# channel 3 - reset, footprints only
resistor("R4", "390", RX, C3 - 1.27, dnp=True, refxy=(RX + 1.27, C3 - 3.2))
resistor("R5", "10k", RX, C3 + 1.27, dnp=True, refxy=(RX + 1.27, C3 + 3.2))
opto("U3", C3, dnp=True)

# USB slide switch: pad 2 (common) = V from the KVM, pad 1 = V to the target, pad 3 open.
# Rotated 180 so the target pad is east of the common pad.
SWX, SWY = 24.0, 3.2
sw = place("SW", "SW1", "V SWITCH", SWX, SWY, rot=180)
label_fp(sw, (SWX - 2.0, 7.0 - 5.6), ref_layer=pcbnew.F_Fab)

for i, (hx, hy) in enumerate(HOLES):
    h = place("H", f"H{i+1}", "M2.5", hx, hy)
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


def diag(netname, a_pad, bend_x, b_pad, end_x):
    """pad a -> horizontal to bend_x -> 45 degrees to the row of pad b -> horizontal into pad b (reached from end_x)."""
    x0, y0 = padpos(*a_pad)
    x1, y1 = padpos(*b_pad)
    d = abs(y1 - y0)
    assert abs((bend_x + d) - end_x) < 1e-6, (netname, bend_x, d, end_x)
    s = 1 if y1 > y0 else -1
    route(netname, a_pad, (bend_x, y0), (end_x, y0 + s * d), b_pad)


# KVM side: J1 -> resistor blocks -> opto LED pins
route("/PWR_DRV", ("J1", 1), (RX - (15.27 - (C1 - 1.27)), 15.27), (RX, C1 - 1.27), ("R1", 1))
route("/PWR_DRV", ("R1", 1), ("R2", 1))
route("/PWR_A", ("R1", 2), ("U1", 1))
route("/LED_SENSE", ("J1", 3), ("U2", 4))
route("/RST_DRV", ("J1", 4), (RX - (C3 - 1.27 - 19.02), 19.02), (RX, C3 - 1.27), ("R4", 1))
route("/RST_DRV", ("R4", 1), ("R5", 1))
route("/RST_A", ("R4", 2), ("U3", 1))


def diag(netname, a_pad, bend_x, b_pad):
    """pad a -> horizontal to bend_x -> 45 degrees down to the row of pad b -> horizontal into pad b."""
    x0, y0 = padpos(*a_pad)
    x1, y1 = padpos(*b_pad)
    d = y1 - y0
    pts = [(bend_x, y0)]
    if abs(d) > 1e-6:
        pts.append((bend_x + abs(d), y1))
    route(netname, a_pad, *pts, b_pad)


# target side: parallel 45-degree lanes down to J2 (pins 6..1 = PWR+, PWR-, PLED+, PLED-, RST+, RST-)
diag("/PWR_SW+", ("U1", 4), 27.0, ("J2", 6))
diag("/PWR_SW-", ("U1", 3), 27.5, ("J2", 5))
diag("/RST_SW+", ("U3", 4), 27.0, ("J2", 2))
route("/RST_SW-", ("U3", 3), ("J2", 1))
route("/PLED_A", ("U2", 1), ("R3", 2))
xv = (padpos("R3", 1)[0] + padpos("R3", 2)[0]) / 2          # PLED- drops between R3's pads
y3 = padpos("J2", 3)[1]
yb = y3 - 3.3
route("/PLED-", ("U2", 2), (xv, padpos("U2", 2)[1]), (xv, yb), (xv + 3.3, y3), ("J2", 3))
diag("/PLED+", ("R3", 1), padpos("R3", 1)[0], ("J2", 4))

# USB: four lines along the top, V through the switch.  Corridor y = 5.9 / 6.6 / 7.3 / 8.0
CORR = {"/USB_V_KVM": 5.9, "/USB_D-": 6.6, "/USB_D+": 7.3, "/USB_GND": 8.0}
j3pins = {"/USB_V_KVM": 1, "/USB_D-": 2, "/USB_D+": 3, "/USB_GND": 4}
j4pins = {"/USB_D-": 2, "/USB_D+": 3, "/USB_GND": 4}
DX = 6.0
for n, cy in CORR.items():
    y3 = padpos("J3", j3pins[n])[1]
    d = y3 - cy
    if n == "/USB_V_KVM":                                   # on to the switch common pad, pad 2
        sx, sy = padpos("SW1", 2)
        route(n, ("J3", 1), (DX, y3), (DX + d, cy), (sx, cy), ("SW1", 2))
    else:
        y4 = padpos("J4", j4pins[n])[1]
        d4 = y4 - cy
        route(n, ("J3", j3pins[n]), (DX, y3), (DX + d, cy), (JX4 - d4, cy), (JX4, y4), ("J4", j4pins[n]))
sx1, sy1 = padpos("SW1", 1)
route("/USB_V_TGT", ("SW1", 1), (sx1, 5.9), ("J4", 1))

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
z.SetThermalReliefSpokeWidth(FromMM(0.5))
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
def text(s, x, y, size=0.8, thick=0.13, just="c", layer=pcbnew.F_SilkS, ang=0):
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


# J1 and J3 pin names, just east of the pads (the right-angle bodies fill the west side)
for nm, y in (("PWR", 15.27), ("GND", 16.52), ("LED", 17.77), ("RST", 19.02)):
    text(nm, 6.0, y, 0.8, 0.12, "l")
text("KVM SIDE", 12.0, 28.2, 0.9, 0.14)
text("TARGET SIDE", 26.0, 28.2, 0.9, 0.14)
text("OFF", 13.6, SWY, 0.8, 0.12, "r")
text("ON", 28.6, SWY, 0.8, 0.12, "l")

# outline of the USB-C breakout (13.4 x 12 mm board, port overhang not drawn), edge flush with ours
bx0, bx1, by0, by1 = JX4 - 2.1, JX4 - 2.1 + 13.4, 9.7 - 6.0, 9.7 + 6.0
for a_, b_ in (((bx0, by0), (bx1, by0)), ((bx1, by0), (bx1, by1)), ((bx1, by1), (bx0, by1)), ((bx0, by1), (bx0, by0))):
    seg(a_, b_, pcbnew.F_SilkS, 0.12)

# back silk: the full pin legend, in the strips that carry no pads
B = pcbnew.B_SilkS
text("ATX OPTO r2", 22.5, 28.0, 0.9, 0.13, layer=B)

# ------------------------------------------------------------------ title block, fill, save
tb = board.GetTitleBlock()
tb.SetTitle("ATX opto harness")
tb.SetRevision("2")
tb.SetDate("2026-12-03")
tb.SetComment(0, "45 x 30 mm, stacks under the HDMI-to-CSI board; USB pass-through, V switched")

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
