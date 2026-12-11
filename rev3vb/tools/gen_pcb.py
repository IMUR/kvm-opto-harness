#!/usr/bin/env python3
"""Generate atx-opto.kicad_pcb (rev 3 VB, SMD) from the schematic netlist plus an explicit placement.

Board-local millimetres, origin = top-left corner, x right, y down.  Net names come from the
schematic export, so the board cannot drift from the schematic.

Same 45 x 30 mm outline, holes, connector positions and pinouts as rev 2.  All SMD parts are on
the top side so the board can be pasted through one stencil and reflowed on a hot plate; the
PicoBlade headers, J4 and SW1 stay through-hole and are hand-soldered afterwards.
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
NS = uuid.UUID("6f1d0c1e-7a57-4c2b-9d0e-a7c0b0a7a003")   # same namespace as gen_sch.py

OX, OY = 101.6, 76.2
W, H = 45.0, 30.0
RC = 3.0
TRK = 0.4
HOLES = [(3.5, 3.5), (3.5, 26.5), (33.5, 26.5)]
XU = 21.63                      # opto centre column (same barrier line as rev 2)
XJ_L, XJ_R = 4.5, 40.5
C1, C2, C3 = 10.8, 16.5, 22.2   # channel centre lines: even 5.7 mm pitch
JX4 = 33.7


# Rev 3: the whole layout is turned 180 degrees inside the outline, so the hole pattern lands
# 3.5 mm from the *right* edge as the HDMI-to-CSI board needs (rev 2 had it mirrored).
# Placement and routing below are still written in rev 2's frame; P() does the turn.
ROT180 = True


def P(x, y):
    if ROT180:
        x, y = W - x, H - y
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


board = pcbnew.BOARD()
bds = board.GetDesignSettings()
bds.SetCopperLayerCount(2)
bds.SetBoardThickness(FromMM(1.6))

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


for n in set(pin2net.values()):
    net(n)

LIB = {
    "R": ("Resistor_SMD", "R_0805_2012Metric"),
    "LED": ("LED_SMD", "LED_0805_2012Metric"),
    "U": ("Package_DIP", "SMDIP-4_W9.53mm"),
    "F": ("Fuse", "Fuse_1206_3216Metric"),
    "JP": ("Jumper", "SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"),
    "SOT23": ("Package_TO_SOT_SMD", "SOT-23"),
    "SOT23_6": ("Package_TO_SOT_SMD", "SOT-23-6"),
    "J4P": ("Connector_Molex", "Molex_PicoBlade_53048-0410_1x04_P1.25mm_Horizontal"),
    "J6P": ("Connector_Molex", "Molex_PicoBlade_53048-0610_1x06_P1.25mm_Horizontal"),
    "HDR": ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"),
    "SW": ("atx-opto", "SW_Slide_SPDT_RA_SK12D07VG3"),
    "H": ("MountingHole", "MountingHole_2.7mm_M2.5"),
}
fps = {}


def place(kind, ref, value, x, y, rot=0):
    lib, name = LIB[kind]
    libdir = os.path.join(PROJ, "footprints", "atx-opto.pretty") if lib == "atx-opto" else f"{FPDIR}/{lib}.pretty"
    fp = pcbnew.FootprintLoad(libdir, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees((rot + (180 if ROT180 else 0)) % 360)
    fp.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(NS, "sym-" + ref))))
    if kind == "H":
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                fp.Remove(g)
    for pad in fp.Pads():
        key = f"{ref}.{pad.GetNumber()}"
        if key in pin2net:
            pad.SetNet(net(pin2net[key]))
    # references live on the fab layer (assembly drawing); value hidden
    for t, vis in ((fp.Reference(), True), (fp.Value(), False)):
        t.SetLayer(pcbnew.F_Fab)
        t.SetVisible(vis)
        t.SetTextSize(VECTOR2I(FromMM(0.5), FromMM(0.5)))
        t.SetTextThickness(FromMM(0.08))
        t.SetKeepUpright(True)
        t.SetPosition(P(x, y))
    board.Add(fp)
    fps[ref] = fp
    return fp


# ------------------------------------------------------------------ placement
# through-hole: same spots as rev 2
place("J4P", "J1", "KVM", XJ_L, 15.27, 270)            # PWR GND LED RST, pin 1 at the top
place("J4P", "J3", "KVM USB", XJ_L, 7.4, 270)          # V D- D+ G, pin 1 at the top
place("J6P", "J2", "MOBO", XJ_R, 24.525, 90)           # pin 1 at the bottom
place("HDR", "J4", "USB-C BREAKOUT", JX4, 5.9, 0)      # V D- D+ G, pin 1 at the top
place("SW", "SW1", "V SWITCH", 24.0, 3.2, 180)         # pad 1 (x 24) = fuse side, pad 2 (x 22) = common
for i, (hx, hy) in enumerate(HOLES):
    h = place("H", f"H{i+1}", "M2.5", hx, hy)
    h.Reference().SetVisible(False)

# optos (gull-wing DIP-4, pads 9.53 mm apart across the barrier)
place("U", "U1", "PC817S", XU, C1, 0)
place("U", "U2", "PC817S", XU, C2, 180)                # LED on the target side
place("U", "U3", "PC817S", XU, C3, 0)

# KVM side
place("R", "R1", "390", 13.3, 9.53, 0)
place("R", "R2", "10k", 12.3875, 12.3, 270)             # pin 1 at the top
place("R", "R6", "1k", 10.0, 16.0, 0)
place("LED", "D3", "yellow", 13.4, 16.0, 180)           # anode (pin 2) toward R6
place("R", "R4", "390", 13.3, 20.93, 0)
place("R", "R5", "10k", 12.3875, 23.645, 270)
place("R", "R7", "1k", 7.4625, 23.5, 270)
place("LED", "D4", "yellow", 8.4, 27.6, 180)

# target side
place("R", "R3", "390", 34.4, 20.775, 180)              # pin 1 toward J2
place("LED", "D2", "green", 28.9, 19.4, 270)            # cathode (pin 1) at the top, toward U2
place("JP", "JP1", "D2 BYPASS", 31.2, 19.4, 270)        # pin 1 (PLED_A) at the top

# USB lane
place("SOT23", "U6", "CH213K", 8.4, 3.0, 0)             # 1 GND (left top), 2 VOUT (left bottom), 3 VIN (right)
place("R", "R8", "2.2k", 12.05, 3.0, 0)
place("LED", "D1", "red", 15.0, 3.0, 270)              # cathode at the top
place("F", "F1", "0.5A PTC", 30.0, 2.0, 0)
place("SOT23_6", "U7", "USBLC6-2SC6", 29.75, 6.95, 0)    # flow-through: D- top row, D+ bottom row


# ------------------------------------------------------------------ copper
def padpos(ref, num):
    for pad in fps[ref].Pads():
        if pad.GetNumber() == str(num):
            p = pad.GetPosition()
            x, y = pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY
            if ROT180:
                x, y = W - x, H - y
            return (round(x, 4), round(y, 4))
    raise KeyError((ref, num))


def pt(p, netname):
    if isinstance(p[0], str):
        got = pin2net[f"{p[0]}.{p[1]}"]
        assert got == netname, (netname, p, got)
        return padpos(*p)
    return p


def route(netname, *pts, layer=pcbnew.F_Cu, width=TRK):
    xy = [pt(p, netname) for p in pts]
    for a, b in zip(xy, xy[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(FromMM(width))
        t.SetLayer(layer)
        t.SetNet(nets[netname])
        board.Add(t)


def via(netname, x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y))
    v.SetWidth(FromMM(0.8))
    v.SetDrill(FromMM(0.4))
    v.SetNet(nets[netname])
    board.Add(v)


B = pcbnew.B_Cu
G, UG = "/GND", "/USB_GND"

# ---- USB V lane: J4 (target VBUS) -> F1 -> SW1 -> U6 -> J3 (P4 5 V)
route("/USB_V_TGT", ("F1", 2), (32.7, 2.0)); via("/USB_V_TGT", 32.7, 2.0)
route("/USB_V_TGT", (32.7, 2.0), (JX4, 3.0), ("J4", 1), layer=B)
route("/USB_V_F", ("F1", 1), (28.6, 5.0), (24.0, 5.0), ("SW1", 1))
route("/USB_V_SW", ("SW1", 2), (22.0, 5.0), (10.45, 5.0), (10.45, 3.0))
route("/USB_V_SW", ("U6", 3), ("R8", 1))
route("/USB_V_KVM", ("J3", 1), (6.2, 7.4), (6.2, 4.6), (6.85, 3.95), ("U6", 2))
route("/USB_V_LED", ("R8", 2), (13.9, 3.0), (14.8375, 3.9375), ("D1", 2))
route(UG, ("U6", 1), (6.3, 2.05)); via(UG, 6.3, 2.05)
route(UG, ("D1", 1), (15.0, 1.3), (16.0, 1.3)); via(UG, 16.0, 1.3)

# ---- USB data: corridor D- y 6.0 / D+ y 7.9 through U7, then 45-degree into J4
route("/USB_D-", ("J3", 2), (7.2, 8.65), (9.85, 6.0), ("U7", 1))
route("/USB_D-", ("U7", 1), ("U7", 6))                  # flow-through under the body
route("/USB_D-", ("U7", 6), (30.8875, 4.4), (35.4, 4.4), (35.4, 8.44), ("J4", 2))   # round the top of J4.1
route("/USB_D+", ("J3", 3), (7.2, 9.9), (9.2, 7.9), ("U7", 3))
route("/USB_D+", ("U7", 3), ("U7", 4))
route("/USB_D+", ("U7", 4), (31.9, 8.91), (31.9, 10.0), (32.88, 10.98), ("J4", 3))
route(UG, ("U7", 2), (27.55, 6.95)); via(UG, 27.55, 6.95)
route("/USB_V_TGT", ("U7", 5), (32.0, 6.95), (33.05, 5.9), ("J4", 1))

# ---- power-button channel (KVM side)
route("/PWR_DRV", ("J1", 1), (6.6475, 15.27), ("R1", 1))
route("/PWR_DRV", ("R1", 1), ("R2", 1))
route("/PWR_DRV", ("R6", 1), (10.0 - 0.9125, 21.9175 - (10.0 - 0.9125)))
route("/PWR_A", ("R1", 2), ("U1", 1))
route("/PWR_LED", ("R6", 2), ("D3", 2))
route(G, ("U1", 2), (15.0, 12.07)); via(G, 15.0, 12.07)
route(G, ("R2", 2), (10.6, 13.2125)); via(G, 10.6, 13.2125)
route(G, ("D3", 1), (16.2, 16.0))

# ---- LED sense (KVM side)
route("/LED_SENSE", ("J1", 3), ("U2", 4))
route(G, ("U2", 3), (16.865, 14.0), (15.6, 14.0)); via(G, 15.6, 14.0)

# ---- reset channel (KVM side)
route("/RST_DRV", ("J1", 4), (6.0, 19.02), (7.91, 20.93), ("R4", 1))
route("/RST_DRV", ("R4", 1), ("R5", 1))
route("/RST_DRV", ("R7", 1), (7.4625, 20.4825))
route("/RST_A", ("R4", 2), ("U3", 1))
route("/RST_LED", ("R7", 2), ("D4", 2))
route(G, ("U3", 2), (15.0, 23.47)); via(G, 15.0, 23.47)
route(G, ("R5", 2), (12.3875, 25.85)); via(G, 12.3875, 25.85)
route(G, ("D4", 1), (10.6, 27.6)); via(G, 10.6, 27.6)

# ---- target side: parallel 45-degree lanes to J2 (pins 6..1 = PWR+, PWR-, PLED+, PLED-, RST+, RST-)
route("/PWR_SW+", ("U1", 4), (27.0, 9.53), (35.745, 18.275), ("J2", 6))
route("/PWR_SW-", ("U1", 3), (27.5, 12.07), (34.955, 19.525), ("J2", 5))
route("/RST_SW+", ("U3", 4), (27.5, 20.93), (29.845, 23.275), ("J2", 2))
route("/RST_SW-", ("U3", 3), (27.5, 23.47), (28.555, 24.525), ("J2", 1))
route("/PLED+", ("J2", 4), ("R3", 1))
route("/PLED_R", ("R3", 2), (31.2, 20.775), (29.34, 20.775), ("D2", 2))
route("/PLED_R", ("JP1", 2), (31.2, 20.775))
route("/PLED_A", ("JP1", 1), (29.2, 18.75), ("D2", 1))
route("/PLED_A", ("D2", 1), (28.9, 17.77), ("U2", 1))
# PLED- crosses the PLED+ chain on the back copper
route("/PLED-", ("U2", 2), (28.3, 15.23)); via("/PLED-", 28.3, 15.23)
route("/PLED-", (28.3, 15.23), (35.095, 22.025), ("J2", 3), layer=B)


# ------------------------------------------------------------------ ground pours (back copper)
def zone(netname, name, poly, layer=pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets[netname])
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in poly:
        q = P(x, y)
        o.Append(q.x, q.y)
    z.SetLocalClearance(FromMM(0.3))
    z.SetMinThickness(FromMM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(FromMM(0.4))
    z.SetThermalReliefSpokeWidth(FromMM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)


# USB ground: a strip under the USB lane plus the J3 and J4 blocks (return path under D+/D-)
zone(UG, "USB_GND", [(0, 0), (W, 0), (W, 16.6), (30.6, 16.6), (30.6, 8.8), (9.0, 8.8), (9.0, 12.9), (0, 12.9)])
# P4 ground: KVM side only, 5 mm clear of every target pad
zone(G, "P4_GND", [(0, 13.5), (9.6, 13.5), (9.6, 9.4), (20.2, 9.4), (20.2, H), (0, H)])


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
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    q = lambda a: (c[0] + RC * math.cos(math.radians(a)), c[1] + RC * math.sin(math.radians(a)))
    s.SetArcGeometry(P(*q(a0)), P(*q(a0 + 45)), P(*q(a0 + 90)))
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
                       "r": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[{"l": "r", "r": "l", "c": "c"}[just] if ROT180 else just])
    t.SetTextAngleDegrees(ang)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    t.SetPosition(P(x, y))
    board.Add(t)


S, ST = 0.8, 0.13
for nm, y in (("PWR", 15.27), ("GND", 16.52), ("LED", 17.77), ("RST", 19.02)):
    text(nm, 6.0, y, S, 0.12, "l")
text("OFF", 17.9, 1.0, S, ST)
text("ON", 26.1, 1.0, S, ST)
text("VBUS", 12.05, 1.35, S, ST)             # D1: target is powering the KVM
text("PWR", 13.2, 14.45, S, ST)               # D3: power command sent
text("RST", 5.9, 28.95, S, ST)                # D4: reset command sent
text("TGT ON", 31.2, 22.3, S, ST)            # D2: target is on
text("BYP", 31.2, 17.2, S, ST)
text("KVM", 15.5, 28.6, 0.8, 0.13)
text("TARGET", 27.0, 28.6, 0.8, 0.13)

# outline of the USB-C breakout (13.4 x 12 mm), edge flush with ours, as rev 2
bx0, bx1, by0, by1 = JX4 - 2.1, JX4 - 2.1 + 13.4, 9.7 - 6.0, 9.7 + 6.0
for a_, b_ in (((bx0, by0), (bx1, by0)), ((bx1, by0), (bx1, by1)), ((bx1, by1), (bx0, by1)), ((bx0, by1), (bx0, by0))):
    seg(a_, b_, pcbnew.F_SilkS, 0.12)

BS = pcbnew.B_SilkS
text("ATX OPTO r3 VB", 26.0, 24.0, 0.9, 0.13, layer=BS)
text("reflow top first", 26.0, 25.4, 0.8, 0.12, layer=BS)

# ------------------------------------------------------------------ title block, fill, save
tb = board.GetTitleBlock()
tb.SetTitle("ATX opto harness")
tb.SetRevision("3 VB")
tb.SetDate("2026-12-10")
tb.SetComment(0, "SMD version: indicator LEDs, polyfuse + ideal diode + ESD on the USB lane")
bds.SetAuxOrigin(VECTOR2I(FromMM(OX), FromMM(OY + H)))   # physical bottom-left
bds.SetGridOrigin(P(0, 0))

pcbnew.SaveBoard(OUT, board)
import write_pro  # noqa: E402
write_pro.patch(OUT.replace(".kicad_pcb", ".kicad_pro"))
board = pcbnew.LoadBoard(OUT)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(OUT, board)
print("wrote", os.path.abspath(OUT), "nets:", len(nets), "tracks+vias:", len(board.GetTracks()))
