# Rev 3 VB: all-SMD version with indicators and an on-board USB-C (preliminary)

Same 45 x 30 mm outline and the same J1/J2/J3 pinouts as rev 2, so rev 2 cables fit. Every part is SMD on the top side, so the board takes one stencil and a hot plate; the only through-hole items are the USB-C shell tabs.

The HDMI-to-CSI adapter's hole pattern sits 3.5 mm from one edge and 11.5 mm from the other. Rev 2 had it on the KVM side; rev 3 VB puts it on the target side, as the adapter needs. Both 4-pin PicoBlades (KVM and USB) sit side by side on the KVM edge; the USB-C and the 6-pin share the target edge. Three of the adapter's four holes are used; the one under the USB-C is dropped. On the KVM side the six resistors stack in one column below the third hole, numbered by channel: R1, R2, R4 for power and R5, R6, R7 for reset (R3 is the target-side sense resistor).

![top](docs/rev3vb-top.png)

## What changed from rev 2

| Area | Rev 2 | Rev 3 VB |
|---|---|---|
| Optos | PC817 DIP-4 | PC817 gull-wing (SMDIP-4, 9.53 mm), all three fitted |
| Resistors | axial | 0805 (0603 for the CC pull-downs) |
| Connectors | through-hole right-angle PicoBlades; USB header on its own edge | SMD right-angle PicoBlades (53261), same pinout; KVM and USB headers side by side on the KVM edge |
| USB to the target | 4-pin header for a USB-C breakout | on-board 16-pin USB-C, D+/D- tied for either orientation, 5.1 k CC pull-downs |
| V switch | SK12D07VG3 through-hole | SMD right-angle slide switch, G-Switch MK-12C02-G015 (1 A); dual-fit footprint also takes the owner-sourced 8.1 x 2.7 mm switch; actuator sticks out about 0.5 mm past the edge |
| Indicators | none | D1 VBUS (red), D2 target on (green), D3 PWR sent, D4 RST sent (yellow) |
| USB V lane | J3 to SW1 to J4 | USB-C to F1 PTC 0.5 A to SW1 to U6 LM66100 ideal diode (with C1, 1 µF input cap) to J3 |
| Holes | 3, mirrored against the adapter | 3 on the adapter's pattern (the one under the USB-C is dropped) |
| Opto pitch | 5.7 / 6.755 mm | even 5.82 mm, packed between the USB data lines and the third hole |
| Grounds | P4 GND pour (back) | P4 GND pour (back, KVM side) plus a separate USB_GND pour under the USB lane |

The ESD clamp from the first rev 3 VB pass (USBLC6) was dropped: with the USB-C on board there was no room for it next to the connector without going below 0603.

## Indicator behaviour

- **D1 VBUS:** lights only when SW1 is ON *and* the target is supplying 5 V. The node sits between SW1 and the ideal diode, so the P4's own rail cannot light it.
- **D2 TGT ON:** sits in series with the sense opto's LED and is powered by the motherboard's PLED pair, so it needs no new supply. It adds about 2 V of drop. On a 3.3 V PLED source (such as Pi GPIO), bridge **JP1** to bypass it, which restores rev 2 behaviour.
- **D3 PWR / D4 RST:** "command sent". They light while the GPIO is high. They do not confirm that the target saw the press.

## Checks

| Check | Result |
|---|---|
| Schematic netlist against the intended circuit (`tools/netcheck.py`) | Match: 26 nets, 78 pins |
| DRC with the 5 mm KVM/TARGET rule | 0 violations, 0 unconnected |
| Barrier rule live | At 8 mm it flags 32 items |
| Actual barrier | 5.2 mm from the P4 GND pour to the nearest target pad; 7.5 mm pad to pad across each opto |

## Open items (before ordering)

- **USB-C footprint** is KiCad's HRO TYPE-C-31-M-12; checked against the seller drawing of the 16-pin part on hand (pads, slots, pegs and front edge all match).
- **Slide switch footprint** is dual fit: G-Switch MK-12C02-G015 (1 A at 6 V, from its datasheet land pattern) or the owner-sourced 8.1 x 2.7 mm switch (from the seller drawing). Paste apertures cover only the area both parts use. Print it 1:1 and check both parts; the owner-sourced switch is likely rated about 50 mA, so use the G-Switch on the USB lane. Test which slide direction is ON on whichever part is fitted.
- **SMD PicoBlade orientation:** check the latch side against your existing cables before soldering (rev 2 had one fitted reversed).
- **USB-C fine pitch:** D+/D- and CC use 0.2 mm tracks and 0.5 / 0.25 mm vias at the connector; both are within PCBWay's standard process.
- **U6 is a TI LM66100** (SC-70-6) ideal diode, chosen when the WCH CH213K went out of stock. Pinout from TI's datasheet: 1 VIN, 2 GND, 3 CE (tied to VOUT for reverse blocking), 4 NC, 5 ST (to GND), 6 VOUT. C1 is its 1 µF input cap. Check the pin-1 dot in the placement preview.
- **D2 brightness** in series with the opto at motherboard PLED currents needs a bench test (ASUS and Pi).
- **LED visibility** when stacked under the HDMI-to-CSI board has not been checked.
- **Third-hole standoff:** R6 sits about 0.06 mm inside a 2.95 mm radius around H3. Check the real standoff or screw head before ordering.
- **D+ clearance:** U1 pin 1 is 0.285 mm from the D+ track (rule 0.25).
- **Silk** text is 0.8 mm, at the fab minimum. J1's labels are single letters (P G L R); the legend is on the back.

## Files

`tools/build.sh` regenerates everything: schematic, netlist check, board, DRC, Gerbers (including F.Paste for the stencil), drill files, the top-side placement file and the renders.

For fab assembly (JLCPCB or PCBWay), `fab/assembly/` has each fab's BOM and placement file; see [its README](fab/assembly/README.md). Only JP1 is left for hand soldering.
