#!/usr/bin/env python3
"""Generate atx-opto.kicad_pcb (rev 3 VB, SMD) from the schematic netlist plus an explicit placement.

Board-local millimetres, origin = top-left corner, x right, y down.  Net names come from the
schematic export, so the board cannot drift from the schematic.

Same 45 x 30 mm outline and connector pinouts as rev 2.  Everything is SMD on the top side
(one stencil, hot-plate reflow); only the USB-C shell tabs are through-hole.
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
# HC100F hole pattern mirrored against the circuit (3.5 mm in from the target-side edge).
# The hole under the USB-C is dropped; the other three are used.
HOLES = [(11.5, 3.5), (41.5, 26.5), (11.5, 26.5)]   # third hole back: the resistors stack below it
XU = 21.63                      # opto centre column (same barrier line as rev 2)
# Opto distribution.  The KVM column rows are the opto pin rows, so the optos are packed between
# the two hard limits: U1 pin 1 as close to the USB D+ line as clearance allows (pad edge 0.285 mm
# from the track), U3 pin 1 as high as a resistor still clears the third mounting hole (22.6 max).
PITCH = 5.82                    # opto pitch; a third of it (1.94) is the row pitch between U2 and U3
Y11 = 10.9                      # U1 pin 1 row
C1 = Y11 + 1.27
C2, C3 = C1 + PITCH, C1 + 2 * PITCH


# Placement and routing below are written in rev 2's frame (KVM left, target right, USB lane at
# the top); P() turns that frame 180 degrees into the physical board.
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
    "SC70_6": ("Package_TO_SOT_SMD", "SOT-363_SC-70-6"),
    "C0603": ("Capacitor_SMD", "C_0603_1608Metric"),
    "J4P": ("Connector_Molex", "Molex_PicoBlade_53261-0471_1x04-1MP_P1.25mm_Horizontal"),
    "J6P": ("Connector_Molex", "Molex_PicoBlade_53261-0671_1x06-1MP_P1.25mm_Horizontal"),
    "USBC": ("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12"),
    "SW": ("atx-opto", "SW_Slide_SPDT_SMD_RA_DualFit"),
    "R0603": ("Resistor_SMD", "R_0603_1608Metric"),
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
# both 4-pin PicoBlades on the KVM edge, mating faces flush with it
place("J4P", "J3", "KVM USB", 2.6, 9.0, 270)           # the pair is centred on the board edge; pins at x 5.0: V 7.125, D- 8.375, D+ 9.625, G 10.875
place("J4P", "J1", "KVM", 2.6, 21.0, 270)              # pins at x 5.0: PWR 19.125, GND 20.375, LED 21.625, RST 22.875
place("USBC", "J4", "USB-C 16P", 41.35, 5.6, 90)       # target edge, top; opening flush with the edge
place("J6P", "J2", "MOBO", 41.8, 18.17, 90)            # target edge under the USB-C; pins y 15.045 (6) .. 21.295 (1)
place("SW", "SW1", "V SWITCH", 23.0, 2.26, 180)        # actuator over the top edge; pad 1 x 25.25, pad 2 (common) x 22.25; dual fit: owner switch or G-Switch MK-12C02-G015
for i, (hx, hy) in enumerate(HOLES):
    h = place("H", f"H{i+1}", "M2.5", hx, hy)
    h.Reference().SetVisible(False)

# optos (gull-wing DIP-4, pads 9.53 mm apart across the barrier)
place("U", "U1", "PC817S", XU, C1, 0)
place("U", "U2", "PC817S", XU, C2, 180)                # LED on the target side
place("U", "U3", "PC817S", XU, C3, 0)

# KVM side, two columns.  Resistor column (x 9.9): all six KVM resistors, numbered by channel
# (R1 R2 R4 power, R5 R6 R7 reset), stacked under the third mounting hole.  LED column (x 13.3): D3, D4.
# Ground vias in one column at x 15.3 beside the opto pads.  Every row is an opto pin row, except the
# two rows that split the U2 pin 3 .. U3 pin 1 gap in thirds (U3 pin 2 is above the hole limit).
KX = 13.3
GX = 15.3
RX = 9.9
YR1 = C1 - 1.27                                        # U1 pin 1 row
YR2 = C1 + 1.27                                        # U1 pin 2 row (ground)
YR4 = C2 - 1.27                                        # U2 pin 3 row (ground)
YR6 = C3 - 1.27                                        # U3 pin 1 row
RP = (YR6 - YR4) / 3                                   # 1.94: 0805 courtyards just clear
YR5, YR7 = YR4 + RP, YR4 + 2 * RP
place("R", "R1", "390", RX, YR1, 0)                   # PWR series, straight to U1 pin 1
place("R", "R2", "10k", RX, YR2, 0)                   # PWR boot guard, shares U1 pin 2's ground via
place("R", "R4", "1k", RX, YR4, 0)                    # D3 drive
place("LED", "D3", "yellow", KX, YR4, 180)            # anode toward R4, cathode shares U2 pin 3's ground via
place("R", "R5", "10k", RX, YR5, 0)                   # RST boot guard, own ground via
place("R", "R7", "1k", RX, YR7, 0)                    # D4 drive
place("LED", "D4", "yellow", KX, YR7, 180)            # anode toward R7
place("R", "R6", "390", RX, YR6, 0)                   # RST series, straight to U3 pin 1

# target side: R3 / D2 on the PLED+ line, JP1 under D2
place("R", "R3", "390", 36.4, 17.545, 180)             # pin 1 toward J2
place("LED", "D2", "green", 32.9, 17.545, 0)           # cathode (pin 1) toward U2
place("R0603", "JP1", "D2 BYPASS", 32.9, 19.25, 0)     # 0603 pads: bridge with solder (or a 0R) to bypass D2

# USB lane
UROT, CROT = 180, 0
YU = 7.125                                              # U6 row: level with J3 pin 1 (V)
place("SC70_6", "U6", "LM66100", 18.0, YU - 0.65, UROT)  # VIN (1) east and VOUT (6) west, both on the YU row
place("C0603", "C1", "1uF", 23.75, YU, CROT)            # U6 input cap, on the same row past the switch drop
place("R", "R8", "2.2k", 27.7, 7.125 - 0.95, 0)       # same row as U6's input, other side of the switch
place("LED", "D1", "red", 28.6125 + 0.9375, 3.85, 180)   # anode straight under R8 pin 2; on the R10 row
place("F", "F1", "0.5A PTC", 31.9, 1.75, 0)             # pin 1 (switch side) left
place("R0603", "R9", "5.1k", 34.2, 7.4, 180)           # CC1: pin 1 (CC) right, pin 2 (GND) left
place("R0603", "R10", "5.1k", 34.4, 3.85, 180)          # CC2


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


def via(netname, x, y, d=0.8, drill=0.4):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y))
    v.SetWidth(FromMM(d))
    v.SetDrill(FromMM(drill))
    v.SetNet(nets[netname])
    board.Add(v)


B = pcbnew.B_Cu
G, UG = "/GND", "/USB_GND"
DW = 0.2      # USB data / CC width at the 0.5 mm-pitch connector
SV = dict(d=0.5, drill=0.25)     # small vias in the USB-C fan-out

# ---- USB-C (J4): grounds to the shell tabs, VBUS, CC, D+/D- tied for either plug orientation
route(UG, ("J4", "A12"), (37.6, 2.35), (37.6, 1.28), width=0.3)
route(UG, ("J4", "A1"), (37.6, 8.85), (37.6, 9.92), width=0.3)
route("/USB_V_TGT", ("F1", 2), (36.2, 1.75), (36.2, 3.15), ("J4", "A9"), width=0.3)
route("/USB_V_TGT", ("J4", "A4"), (36.05, 8.05), width=0.3); via("/USB_V_TGT", 36.05, 8.05, 0.6, 0.3)
route("/USB_V_TGT", (36.05, 8.05), (35.3, 8.8), (34.6, 8.8), (34.6, 1.75), layer=B, width=0.3)
via("/USB_V_TGT", 34.6, 1.75, 0.6, 0.3)
route("/USB_CC2", ("J4", "B5"), ("R10", 1), width=DW)
# D1 and R10 share one ground via on their common row
route(UG, ("D1", 1), (32.25, 3.85), ("R10", 2)); via(UG, 32.25, 3.85, 0.6, 0.3)
route("/USB_CC1", ("J4", "A5"), (35.2, 6.85), ("R9", 1), width=DW)
route(UG, ("R9", 2), (33.375, 8.45)); via(UG, 33.375, 8.45)
# D+: B6 and A6 joined by a short loop in front of the pad row (under the receptacle)
route("/USB_D+", ("J4", "B6"), (38.5, 4.85), (38.5, 5.85), ("J4", "A6"), width=DW)
# D-: B7 drops to the back copper in front of the pads and rejoins A7's line behind them
route("/USB_D-", ("J4", "B7"), (38.75, 6.35), width=DW); via("/USB_D-", 38.75, 6.35, **SV)
route("/USB_D-", (38.75, 6.35), (38.0, 5.6), (35.95, 5.6), (35.2, 4.85), layer=B, width=DW)
via("/USB_D-", 35.2, 4.85, **SV)
# corridor to J3: straight runs level with J3's D- and D+ pins (one bend each)
# D- runs straight off A7, parallel to D+; the B7 via tees in from just below the line
YA7 = 5.35
route("/USB_D-", ("J4", "A7"), (32.3, YA7), (32.3 - (8.375 - YA7), 8.375), ("J3", 2), width=DW)
route("/USB_D-", (35.2, YA7), (35.2, 4.85), width=DW)
route("/USB_D+", ("J4", "A6"), (32.6, 5.85), (32.6 - (9.625 - 5.85), 9.625), ("J3", 3), width=DW)

# ---- V lane: J4 VBUS -> F1 -> SW1 -> U6 ideal diode -> J3 (P4 5 V)
YV = 7.125 - 0.95                                       # V_SW row
# level run at YF: clears the dual-fit switch's tab pad below it and enters F1 pad 1 above its centre
YF = 2.2
route("/USB_V_F", (25.5, 3.9), (25.5, YF), (padpos("F1", 1)[0], YF))
route("/USB_V_SW", ("SW1", 2), (22.25, YV), (22.25, YU))  # straight down from the switch ...
route("/USB_V_SW", (22.25, YU), ("U6", 1), width=0.3)       # ... left into U6 VIN on the J3 V row
route("/USB_V_SW", (22.25, YU), ("C1", 1))                   # ... and right into U6's input cap
route(UG, ("C1", 2), (25.5, YU)); via(UG, 25.5, YU, 0.6, 0.3)
route("/USB_V_SW", (22.25, YV), ("R8", 1))              # ... and right
route("/USB_V_LED", ("D1", 2), ("R8", 2))               # straight down
route("/USB_V_KVM", ("U6", 6), ("J3", 1), width=0.3)    # one straight run to the P4
# LM66100: CE tied to VOUT (reverse-current blocking) by a short run under the body; GND and ST each to a via
_ux = 18.0
_p3, _p2, _p5 = padpos("U6", 3), padpos("U6", 2), padpos("U6", 5)
route("/USB_V_KVM", ("U6", 3), (_ux + 0.2, _p3[1]), (_ux + 0.2, YU - 0.225), (_ux - 0.025, YU), ("U6", 6), width=0.2)
route(UG, ("U6", 2), (_ux + 2.0, _p2[1]), width=0.3); via(UG, _ux + 2.0, _p2[1], 0.5, 0.25)
route(UG, ("U6", 5), (_ux - 2.0, _p5[1]), width=0.3); via(UG, _ux - 2.0, _p5[1], 0.5, 0.25)
route(UG, ("J3", 4), (6.6, 10.6)); via(UG, 6.6, 10.6)

# ---- power channel (KVM side): J1 PWR -> one bend into R4 -> down the pad column to R2, R1
route("/PWR_DRV", ("J1", 1), (8.9875 - (19.125 - YR4), 19.125), ("R4", 1))
route("/PWR_DRV", ("R4", 1), ("R2", 1), ("R1", 1))
route("/PWR_A", ("R1", 2), ("U1", 1))
route(G, ("R2", 2), (GX, YR2), ("U1", 2)); via(G, GX, YR2)          # one run, one shared via
route("/PWR_LED", ("R4", 2), ("D3", 2))
route(G, ("D3", 1), (GX, YR4), ("U2", 3)); via(G, GX, YR4)          # one run, one shared via
route(G, ("J1", 2), (3.4, 20.375)); via(G, 3.4, 20.375)

# ---- LED sense (KVM side): crosses the resistor column on the back copper, one bend there
LS = dict(d=0.6, drill=0.3)
YLS = C2 + 1.27                                         # U2 pin 4 row
route("/LED_SENSE", ("J1", 3), (7.6, 21.625)); via("/LED_SENSE", 7.6, 21.625, **LS)
route("/LED_SENSE", (7.6, 21.625), (GX - (21.625 - YLS), 21.625), (GX, YLS), layer=B)
via("/LED_SENSE", GX, YLS, **LS); route("/LED_SENSE", (GX, YLS), ("U2", 4))

# ---- reset channel (KVM side): J1 RST straight into R6's pad -> down the pad column to R7, R5
route("/RST_DRV", ("J1", 4), (8.9875, 22.875))          # lands inside R6 pad 1 (pad spans y 21.84 .. 23.24)
route("/RST_DRV", (8.9875, 22.875), ("R6", 1), ("R7", 1), ("R5", 1))
route("/RST_A", ("R6", 2), ("U3", 1))
route(G, ("R5", 2), (12.1, YR5)); via(G, 12.1, YR5)
route(G, ("U3", 2), (GX, C3 + 1.27)); via(G, GX, C3 + 1.27)
route("/RST_LED", ("R7", 2), ("D4", 2))
route(G, ("D4", 1), (GX, YR7)); via(G, GX, YR7)

# ---- target side: lanes to J2 (pins 6..1 = PWR+, PWR-, PLED+, PLED-, RST+, RST-)
# all four switch lanes leave the optos level and bend at one x, past JP1 / D2 and the TGT label
XB = 32.5
route("/PWR_SW+", ("U1", 4), (XB, C1 - 1.27), (XB + 15.045 - (C1 - 1.27), 15.045), ("J2", 6))
route("/PWR_SW-", ("U1", 3), (XB, C1 + 1.27), (XB + 16.295 - (C1 + 1.27), 16.295), ("J2", 5))
route("/RST_SW+", ("U3", 4), (XB, C3 - 1.27), (XB + (C3 - 1.27) - 20.045, 20.045), ("J2", 2))
route("/RST_SW-", ("U3", 3), (XB, C3 + 1.27), (XB + (C3 + 1.27) - 21.295, 21.295), ("J2", 1))
route("/PLED+", ("J2", 4), ("R3", 1))
route("/PLED_R", ("R3", 2), ("D2", 2))
route("/PLED_R", ("JP1", 2), (33.725, 18.0))
route("/PLED_A", ("JP1", 1), (32.075, 18.0))
route("/PLED_A", ("U2", 1), (27.5, C2 + 1.27), (27.5 + (C2 + 1.27) - 17.545, 17.545), ("D2", 1))
# PLED- crosses the PLED+ chain on the back copper
route("/PLED-", ("U2", 2), (28.3, C2 - 1.27)); via("/PLED-", 28.3, C2 - 1.27)
route("/PLED-", (28.3, C2 - 1.27), (28.3 + 18.795 - (C2 - 1.27), 18.795), (38.2, 18.795), layer=B)
via("/PLED-", 38.2, 18.795)
route("/PLED-", (38.2, 18.795), ("J2", 3))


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
zone(UG, "USB_GND", [(0, 0), (W, 0), (W, 10.9), (0, 10.9)])
# P4 ground: KVM side only, 5 mm clear of every target pad
zone(G, "P4_GND", [(0, 11.5), (20.2, 11.5), (20.2, H), (0, H)])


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
for nm, y in (("P", 19.125), ("G", 20.375), ("L", 21.625), ("R", 22.875)):
    text(nm, 6.3, y, S, 0.12, "l")
text("USB", 6.2, 11.8, S, ST)                # J3
text("ON", 25.8, 8.05, S, ST)                 # SW1 slides toward pad 1 for ON
text("VBUS", 28.6, 7.6, S, ST)               # D1: target is powering the KVM
text("PWR", KX, YR4 - 1.65, S, ST)            # D3: power command sent
text("RST", KX + 0.5, YR7 - 1.65, S, ST)            # D4: reset command sent
text("TGT", 32.9, 15.95, S, ST)               # D2: target is on
text("BYP", 35.6, 19.25, S, ST)
text("KVM", 15.5, 28.6, 0.8, 0.13)
text("TARGET", 27.0, 28.6, 0.8, 0.13)

BS = pcbnew.B_SilkS
text("ATX OPTO r3 VB", 26.0, 24.0, 0.9, 0.13, layer=BS)
text("J1: P G L R = PWR GND LED RST", 17.0, 1.2, 0.8, 0.12, layer=BS)

# ------------------------------------------------------------------ title block, fill, save
tb = board.GetTitleBlock()
tb.SetTitle("ATX opto harness")
tb.SetRevision("3 VB")
tb.SetDate("2026-12-11")
tb.SetComment(0, "All-SMD: indicator LEDs, on-board USB-C, polyfuse + ideal diode on the V lane")
bds.SetAuxOrigin(VECTOR2I(FromMM(OX), FromMM(OY + H)))   # physical bottom-left
bds.SetGridOrigin(P(0, 0))

pcbnew.SaveBoard(OUT, board)
import write_pro  # noqa: E402
write_pro.patch(OUT.replace(".kicad_pcb", ".kicad_pro"))
board = pcbnew.LoadBoard(OUT)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(OUT, board)
print("wrote", os.path.abspath(OUT), "nets:", len(nets), "tracks+vias:", len(board.GetTracks()))
