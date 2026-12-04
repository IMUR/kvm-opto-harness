#!/usr/bin/env python3
"""Merge the board's design rules and net classes into atx-opto.kicad_pro."""
import json, os, sys

KVM = ["GND", "/PWR_DRV", "/PWR_A", "/LED_SENSE", "/RST_DRV", "/RST_A"]
USB = ["/USB_V_KVM", "/USB_V_TGT", "/USB_D-", "/USB_D+", "/USB_GND"]
TARGET = ["/PWR_SW+", "/PWR_SW-", "/PLED+", "/PLED-", "/PLED_A", "/RST_SW+", "/RST_SW-"]


def patch(path):
    p = json.load(open(path))
    base = dict(p["net_settings"]["classes"][0])
    base.update(clearance=0.25, track_width=0.4, via_diameter=0.8, via_drill=0.4)
    p["net_settings"]["classes"] = [dict(base, name=n) for n in ("Default", "KVM", "TARGET", "USB")]
    p["net_settings"]["netclass_patterns"] = (
        [{"netclass": "KVM", "pattern": n} for n in KVM]
        + [{"netclass": "TARGET", "pattern": n} for n in TARGET]
        + [{"netclass": "USB", "pattern": n} for n in USB])
    r = p["board"]["design_settings"]["rules"]
    r.update(min_clearance=0.2, min_track_width=0.25, min_copper_edge_clearance=0.5,
             min_hole_clearance=0.25, min_hole_to_hole=0.25, min_through_hole_diameter=0.3)
    p["board"]["design_settings"]["track_widths"] = [0.0, 0.4]
    p["board"]["design_settings"].setdefault("rule_severities", {})["lib_footprint_mismatch"] = "ignore"
    p["board"]["design_settings"]["rule_severities"]["silk_edge_clearance"] = "ignore"  # connector body silk sits at the edge by design
    p["meta"]["filename"] = os.path.basename(path)
    json.dump(p, open(path, "w"), indent=2)


if __name__ == "__main__":
    patch(sys.argv[1])
