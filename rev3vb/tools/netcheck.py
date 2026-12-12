#!/usr/bin/env python3
"""Compare a KiCad netlist (schematic export) against the intended rev 3 VB netlist."""
import re, sys

INTENT = {
    # KVM side (P4 GND referenced)
    "PWR_DRV": "J1.1 R1.1 R2.1 R4.1", "PWR_A": "R1.2 U1.1", "PWR_LED": "R4.2 D3.2",
    "GND": "J1.2 R2.2 U1.2 U2.3 U3.2 R5.2 D3.1 D4.1",
    "LED_SENSE": "J1.3 U2.4",
    "RST_DRV": "J1.4 R6.1 R5.1 R7.1", "RST_A": "R6.2 U3.1", "RST_LED": "R7.2 D4.2",
    # target side (floating)
    "PWR_SW+": "U1.4 J2.6", "PWR_SW-": "U1.3 J2.5",
    "PLED+": "J2.4 R3.1", "PLED_R": "R3.2 D2.2 JP1.2", "PLED_A": "D2.1 JP1.1 U2.1", "PLED-": "U2.2 J2.3",
    "RST_SW+": "U3.4 J2.2", "RST_SW-": "U3.3 J2.1",
    # USB pass-through (not isolated)
    "USB_V_KVM": "J3.1 U6.3 U6.6", "USB_V_SW": "U6.1 SW1.2 R8.1 C1.1", "USB_V_LED": "R8.2 D1.2",
    "USB_V_F": "SW1.1 F1.1", "USB_V_TGT": "F1.2 J4.A4 J4.A9 J4.B4 J4.B9",
    "USB_D-": "J3.2 J4.A7 J4.B7", "USB_D+": "J3.3 J4.A6 J4.B6",
    "USB_CC1": "J4.A5 R9.1", "USB_CC2": "J4.B5 R10.1",
    "USB_GND": "J3.4 J4.A1 J4.A12 J4.B1 J4.B12 J4.S1 U6.2 U6.5 C1.2 D1.1 R9.2 R10.2",
}


def parse(path):
    s = open(path).read()
    nets = s[s.find('(nets'):]
    out = {}
    for m in re.finditer(r'\(net \(code "(\d+)"\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)', nets, re.S):
        out[m.group(2)] = frozenset(f'{r}.{p}' for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(3)))
    return out


if __name__ == "__main__":
    got = parse(sys.argv[1])
    ok = True
    want = {k: frozenset(v.split()) for k, v in INTENT.items()}
    for k, v in want.items():
        g = got.get(k) or got.get('/' + k)
        if g != v:
            ok = False
            print("MISMATCH", k, "want", sorted(v), "got", sorted(g) if g else None)
    extra = [k for k in got if k.lstrip("/") not in want and not k.startswith("unconnected-")]
    if extra:
        ok = False
        print("EXTRA NETS", {k: sorted(got[k]) for k in extra})
    print("schematic netlist == intended netlist:", ok, f"({len(want)} nets, {sum(len(v) for v in want.values())} pins)")
    sys.exit(0 if ok else 1)
