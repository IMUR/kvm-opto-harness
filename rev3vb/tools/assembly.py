#!/usr/bin/env python3
"""Write assembly (PCBA) files for JLCPCB and PCBWay from atx-opto.kicad_pcb.

Outputs in fab/assembly/:
  jlcpcb-bom.csv, jlcpcb-cpl.csv        JLCPCB: Comment / Designator / Footprint / LCSC Part #
  pcbway-bom.csv, pcbway-centroid.csv   PCBWay: manufacturer part numbers; same centroid data

Positions are the centre of each part's pads (KiCad's PicoBlade origins sit on pin 1, and the
assemblers place by body centre), in mm from the board's lower-left corner, Y up, which is the
same frame as fab/atx-opto-top-pos.csv. Rotations are KiCad's; check them in the fab's preview.

Not placed by the fab: JP1 (solder jumper, left open) and H1-H3 (holes). SW1 is the G-Switch
MK-12C02-G015 (1 A); the dual-fit footprint also takes the owner-sourced switch for home builds.
"""
import csv
import os
import sys
from collections import OrderedDict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "fab", "assembly")

DNP = {"JP1": "solder jumper: leave open (bridge by hand for 3.3 V PLED sources)"}
# Parts placed by their footprint origin (the body centre) instead of the pad centre: the switch's
# pads are all on one side of its body, so their centre is not where the part sits.
BY_ORIGIN = {"SW1"}

# value/footprint key -> part data.  LCSC numbers checked on jlcpcb.com / lcsc.com, Dec 2026.
PARTS = {
    "PC817S": dict(desc="Optocoupler, phototransistor, 5 kV, CTR 200-400 %, SMD-4P gull-wing", mfr="GOODWORK",
                   mpn="PC817C", lcsc="C3025164", pkg="SMD-4P (gull-wing)"),
    "390": dict(desc="Resistor 390 ohm 1% 0805", mfr="UNI-ROYAL", mpn="0805W8F3900T5E",
                lcsc="C17655", pkg="0805"),
    "10k": dict(desc="Resistor 10 kohm 1% 0805", mfr="UNI-ROYAL", mpn="0805W8F1002T5E",
                lcsc="C17414", pkg="0805"),
    "1k": dict(desc="Resistor 1 kohm 1% 0805", mfr="UNI-ROYAL", mpn="0805W8F1001T5E",
               lcsc="C17513", pkg="0805"),
    "2.2k": dict(desc="Resistor 2.2 kohm 1% 0805", mfr="UNI-ROYAL", mpn="0805W8F2201T5E",
                 lcsc="C17520", pkg="0805"),
    "5.1k": dict(desc="Resistor 5.1 kohm 1% 0603 (USB-C CC pull-down)", mfr="UNI-ROYAL",
                 mpn="0603WAF5101T5E", lcsc="C23186", pkg="0603"),
    "red": dict(desc="LED red 0805", mfr="NationStar", mpn="NCD0805R1", lcsc="C84256", pkg="0805"),
    "green": dict(desc="LED green 0805", mfr="Hubei KENTO", mpn="KT-0805G", lcsc="C2297", pkg="0805"),
    "yellow": dict(desc="LED yellow 0805", mfr="Hubei KENTO", mpn="KT-0805Y", lcsc="C2296", pkg="0805"),
    "0.5A PTC": dict(desc="PTC resettable fuse, 0.5 A hold, 6 V, 1206", mfr="Littelfuse",
                     mpn="1206L050YR", lcsc="C163512", pkg="1206"),
    "LM66100": dict(desc="Ideal diode 5.5 V 1.5 A, SC-70-6 (1 VIN, 2 GND, 3 CE to VOUT, 4 NC, 5 ST to GND, 6 VOUT)",
                    mfr="Texas Instruments", mpn="LM66100DCKR", lcsc="C2869734", pkg="SC-70-6"),
    "1uF": dict(desc="Capacitor 1 uF 50 V X5R 0603 (U6 input)", mfr="Samsung", mpn="CL10A105KB8NNNC",
                lcsc="C15849", pkg="0603"),
    "USB-C 16P": dict(desc="USB-C receptacle 16-pin, SMD with through-hole shell tabs",
                      mfr="Korean Hroparts (HRO)", mpn="TYPE-C-31-M-12", lcsc="C165948",
                      pkg="SMD + 4 shell tabs"),
    "PB4": dict(desc="PicoBlade header 1x4, 1.25 mm, right angle SMD", mfr="Molex",
                mpn="53261-0471", lcsc="C696092", pkg="SMD, 1.25 mm"),
    "V SWITCH": dict(desc="Slide switch SPDT, right angle SMD, 1 A at 6 V (dual-fit footprint)",
                     mfr="G-Switch", mpn="MK-12C02-G015", lcsc="C2911519", pkg="SMD, 6.6 x 2.7 mm"),
    "PB6": dict(desc="PicoBlade header 1x6, 1.25 mm, right angle SMD", mfr="Molex",
                mpn="53261-0671", lcsc="C17393620", pkg="SMD, 1.25 mm"),
}


def key(fp):
    fpn = str(fp.GetFPID().GetLibItemName())
    if "53261-0471" in fpn:
        return "PB4"
    if "53261-0671" in fpn:
        return "PB6"
    return fp.GetValue()


def refkey(r):
    return (r.rstrip("0123456789"), int(r[len(r.rstrip("0123456789")):] or 0))


def main(pcb):
    b = pcbnew.LoadBoard(pcb)
    org = b.GetDesignSettings().GetAuxOrigin()
    ox, oy = pcbnew.ToMM(org.x), pcbnew.ToMM(org.y)
    rows, skipped = [], []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("H"):
            continue
        if ref in DNP:
            skipped.append(ref)
            continue
        k = key(fp)
        if k not in PARTS:
            sys.exit(f"no part data for {ref} ({k})")
        xs, ys = [], []
        for p in fp.Pads():
            pb = p.GetBoundingBox()
            xs += [pcbnew.ToMM(pb.GetLeft()), pcbnew.ToMM(pb.GetRight())]
            ys += [pcbnew.ToMM(pb.GetTop()), pcbnew.ToMM(pb.GetBottom())]
        x = (min(xs) + max(xs)) / 2 - ox
        y = oy - (min(ys) + max(ys)) / 2
        if ref in BY_ORIGIN:
            x, y = pcbnew.ToMM(fp.GetPosition().x) - ox, oy - pcbnew.ToMM(fp.GetPosition().y)
        rot = fp.GetOrientationDegrees() % 360
        rows.append(dict(ref=ref, k=k, x=x, y=y, rot=rot,
                         fpn=str(fp.GetFPID().GetLibItemName()), smt=not any(
                             p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())))
    rows.sort(key=lambda r: refkey(r["ref"]))
    os.makedirs(OUT, exist_ok=True)

    groups = OrderedDict()
    for r in rows:
        groups.setdefault(r["k"], []).append(r)

    def w(name, header, data):
        with open(os.path.join(OUT, name), "w", newline="") as f:
            cw = csv.writer(f)
            cw.writerow(header)
            cw.writerows(data)

    w("jlcpcb-bom.csv", ["Comment", "Designator", "Footprint", "LCSC Part #"],
      [[PARTS[k]["mpn"] if k in ("PC817S", "LM66100", "USB-C 16P", "PB4", "PB6", "V SWITCH", "1uF") else
        f"{k} {PARTS[k]['pkg']}" if k[0].isdigit() else f"LED {k}",
        ",".join(r["ref"] for r in g), g[0]["fpn"], PARTS[k]["lcsc"]] for k, g in groups.items()])
    cpl = [[r["ref"], f"{r['x']:.4f}mm", f"{r['y']:.4f}mm", "Top", f"{r['rot']:.1f}"] for r in rows]
    w("jlcpcb-cpl.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl)
    w("pcbway-centroid.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl)
    w("pcbway-bom.csv",
      ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value",
       "Package / Footprint", "Type", "Your Instructions / Notes"],
      [[i + 1, ",".join(r["ref"] for r in g), len(g), PARTS[k]["mfr"], PARTS[k]["mpn"],
        PARTS[k]["desc"], PARTS[k]["pkg"], "SMD" if all(r["smt"] for r in g) else "SMD + THT",
        f"LCSC {PARTS[k]['lcsc']} as a cross-reference"] for i, (k, g) in enumerate(groups.items())]
      + [[len(groups) + j + 1, ref, 1, "", "", DNP[ref], "", "DNP", "Do not place"]
         for j, ref in enumerate(sorted(skipped, key=refkey))])
    print(f"assembly: {len(rows)} parts placed in {len(groups)} BOM lines; not placed: {', '.join(skipped)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "atx-opto.kicad_pcb"))
