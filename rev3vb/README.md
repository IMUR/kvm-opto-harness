# Rev 3 VB: SMD version with indicators and USB protection (preliminary)

Same 45 x 30 mm outline and the same connector pinouts as rev 2, so rev 2 cables and the USB-C breakout fit unchanged. The layout is turned 180 degrees inside the outline: the M2.5 holes now sit at x = 11.5 / 41.5 mm (3.5 mm from the right edge), matching the HDMI-to-CSI board, which rev 2 had mirrored. KVM connectors (J1, J3) are on the right edge, the motherboard connector (J2) and the USB-C breakout on the left, and the USB lane and switch along the bottom. The open corner (no hole) is bottom-left, under the breakout. All SMD parts sit on the top side, so the board takes one stencil and a hot plate. The PicoBlade headers, J4 and SW1 stay through-hole and are hand-soldered after reflow.

![top](docs/rev3vb-top.png)

## What changed from rev 2

| Area | Rev 2 | Rev 3 VB |
|---|---|---|
| Optos | PC817 DIP-4 | PC817 gull-wing (SMDIP-4, 9.53 mm), all three fitted |
| Resistors | axial, vertical | 0805, same values |
| Indicators | none | D1 VBUS (red), D2 target on (green), D3 PWR sent, D4 RST sent (yellow) |
| USB V lane | J3 to SW1 to J4 | J4 to F1 PTC 0.5 A to SW1 to U6 CH213K ideal diode to J3 |
| USB data | straight through | USBLC6-2SC6 ESD clamp (flow-through) |
| Opto pitch | 5.7 / 6.755 mm | even 5.7 mm (RST- gets one 45-degree jog) |
| Orientation | holes 3.5 mm from the left edge | holes 3.5 mm from the right edge (whole layout turned 180 degrees) |
| Grounds | P4 GND pour (back) | P4 GND pour (back, KVM side) plus a separate USB_GND pour under the USB lane |

## Indicator behaviour

- **D1 VBUS:** lights only when SW1 is ON *and* the target is supplying 5 V. The node sits between SW1 and the ideal diode, so the P4's own rail cannot light it.
- **D2 TGT ON:** sits in series with the sense opto's LED and is powered by the motherboard's PLED pair, so it needs no new supply. It adds about 2 V of drop. On a 3.3 V PLED source (such as Pi GPIO), bridge **JP1** to bypass it, which restores rev 2 behaviour.
- **D3 PWR / D4 RST:** "command sent". They light while the GPIO is high. They do not confirm that the target saw the press.

## Checks

| Check | Result |
|---|---|
| Schematic netlist against the intended circuit (`tools/netcheck.py`) | Match: 24 nets, 69 pins |
| DRC with the 5 mm KVM/TARGET rule | 0 errors, 0 unconnected; 1 silk-clipping warning on the breakout outline |
| Barrier rule live | At 8 mm it flags 32 items |
| Actual barrier | 5.2 mm from the P4 GND pour to the nearest target pad; 7.5 mm pad to pad across each opto |

## Open items (before ordering)

- **CH213K** pinout (1 GND, 2 VOUT, 3 VIN) is from the WCH datasheet. Confirm stock and the marking orientation.
- **USBLC6-2SC6 VBUS** goes to the target's VBUS (J4.1). D- leaves U7 over the top of J4.1 and enters J4.2 from the right, under the breakout board.
- **D2 brightness** in series with the opto at motherboard PLED currents needs a bench test (ASUS and Pi).
- **LED visibility** when stacked under the HDMI-to-CSI board has not been checked (8-10 mm standoffs).
- **Hole positions** follow the author's finding that rev 2's pattern was mirrored left-right against the HDMI-to-CSI board. Check the stacked orientation (which edges face the P4 and the target) against this render before ordering.
- **Rev 2 items** carry over: the SW1 leg span, the J4 pad-to-edge distance and the PicoBlade mating part numbers.
- **Silk** text is 0.8 mm, at the fab minimum.

## Files

`tools/build.sh` regenerates everything: schematic, netlist check, board, DRC, Gerbers (including F.Paste for the stencil), drill files, the top-side placement file and the renders.
