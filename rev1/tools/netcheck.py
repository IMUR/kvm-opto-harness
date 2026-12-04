#!/usr/bin/env python3
"""Compare a KiCad netlist (schematic export) against the intended netlist."""
import re, sys
INTENT = {
 "PWR_DRV": "J1.1 R1.1 R2.1", "PWR_A": "R1.2 U1.1",
 "GND": "J1.2 R2.2 U1.2 U2.3 U3.2 R5.2",
 "LED_SENSE": "J1.3 U2.4",
 "RST_DRV": "J1.4 R4.1 R5.1", "RST_A": "R4.2 U3.1",
 "PWR_SW+": "U1.4 J2.1", "PWR_SW-": "U1.3 J2.2",
 "PLED+": "J2.3 R3.1", "PLED_A": "R3.2 U2.1", "PLED-": "U2.2 J2.4",
 "RST_SW+": "U3.4 J2.5", "RST_SW-": "U3.3 J2.6",
}
def parse(path):
    s = open(path).read(); nets = s[s.find('(nets'):]; out = {}
    for m in re.finditer(r'\(net \(code "(\d+)"\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)', nets, re.S):
        out[m.group(2)] = frozenset(f'{r}.{p}' for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(3)))
    return out
if __name__ == "__main__":
    got = parse(sys.argv[1]); ok = True
    want = {k: frozenset(v.split()) for k, v in INTENT.items()}
    for k, v in want.items():
        g = got.get(k) or got.get('/' + k)
        if g != v:
            ok = False; print("MISMATCH", k, "want", sorted(v), "got", sorted(g) if g else None)
    extra = [k for k in got if k.lstrip('/') not in want]
    if extra: ok = False; print("EXTRA NETS", extra)
    print("schematic netlist == intended netlist:", ok, f"({len(want)} nets, {sum(len(v) for v in want.values())} pins)")
    sys.exit(0 if ok else 1)
