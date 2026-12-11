# Rev 2: 45 x 30 mm, USB pass-through

Project overview, wiring and first-power-up checks are in the [top-level README](../README.md) and [docs](../docs/).

ESP-KVM (ESP32-P4) to target-PC interface: an isolated ATX power-button driver, a power-LED sense input, an unfitted reset channel, and a switched 4-wire USB pass-through. Sized and drilled to stack under the Waveshare HDMI to CSI Adapter (HC100F outline).

![board](docs/atx-opto-board.png)

Built and working: see the [build log](BUILD-LOG.md).

- Board 45 x 30 mm, 3 mm corner radius, 2 layers, 1.6 mm, all through-hole, no LEDs
- Three M2.5 holes (2.7 mm) at the Waveshare HDMI to CSI Adapter (HC100F) positions: 3.5 mm in, 30 x 23 mm pattern, top-right hole omitted for the USB-C breakout
- KiCad 7 files (opens in 8 and 9)

## Circuit

| Channel | Direction | Parts | Path |
|---|---|---|---|
| Power button | P4 -> target | U1, R1 390, R2 10k | J1 PWR -> R1 -> U1 LED -> P4 GND; R2 from PWR to GND (boot guard); U1 collector/emitter -> J2 PWR+ / PWR- |
| Power-LED sense | target -> P4 | U2, R3 390 | J2 PLED+ -> R3 -> U2 LED -> J2 PLED-; U2 collector -> J1 LED, emitter -> P4 GND |
| Reset (not fitted) | P4 -> target | U3, R4 390, R5 10k | Same shape as the power button on J1 RST and J2 RST+/RST- |
| USB | straight through | J3, SW1, J4 | V through SW1 (default open); D-, D+, G straight; **not isolated** |

Nothing links the KVM and target sides except the optos. No pull-up on LED. The USB ground (J3.4 = J4.4) is deliberately not joined to the opto/P4 GND net.

Wiring rules (same as rev 1, explained in [docs/wiring.md](../docs/wiring.md)): all three P4-side grounds on one P4 GND pin; no wire from P4 GND to any front-panel pin; opto collector to the pin that reads about 3.3 V in soft-off; sense anode toward the rail; same 390 ohm on both channels; GPIO polarity and pins are runtime settings; enable ATX after setting polarity.

## Connectors

All PicoBlade headers are right-angle (53048 series), bodies flush with the board edge.

**J1, KVM ATX** (left edge, top to bottom)

| Pin | Silk | Firmware default | Note |
|---|---|---|---|
| 1 | PWR | GPIO 21 | High = press |
| 2 | GND | P4 GND | The only P4 ground on the board |
| 3 | LED | GPIO 22 | Low = target on; internal pull-up only |
| 4 | RST | GPIO 20 | Dead end until U3/R4/R5 are fitted |

**J3, KVM USB** (left edge, above J1): pin 1 at the top = V, D-, D+, G. Matches the 4-pin MX1.25 USB header on the Waveshare ESP32-P4 boards, clips facing down, as measured by the author. Confirm against your board and cable.

**J2, motherboard** (right edge). **Pin 1 is the bottom pin.** Top to bottom:

| Pin | Net |
|---|---|
| 6 | PWR_SW + (opto collector: the pin that idles high) |
| 5 | PWR_SW - |
| 4 | PLED + |
| 3 | PLED - |
| 2 | RST_SW + |
| 1 | RST_SW - |

Cable: PicoBlade 1x6 plug breaking out into three 2-pin pairs, each pair ending in two 2.54 mm legs wired pin-for-pin; one leg to the motherboard front-panel header, the other takes the chassis plug so the case button and LED keep working. On an ASUS-style 20-pin header: PWR pair to header pins 6 and 8, LED pair to 2 and 4, reset pair to the RESET pins.

**J4, USB-C breakout** (top right): straight 2.54 mm 1x4 header, V D- D+ G from the top. The 12 x 15 mm breakout lies flat on it, flipped so its pins match. Pads at x = 33.7 mm: estimated from a product photo as 2.1 mm in from the breakout's board edge, board 13.4 mm long, so its edge meets ours and the port overhangs about 1.5 mm. Silk shows the 13.4 x 12 mm outline.

**SW1, V switch** (top edge): uxcell SK12D07V-G3 right-angle SPDT slide, 0.5 A 50 V DC. Pad 2 = V from the KVM (common), pad 1 = V to the target, pad 3 unused: **default OPEN**. V on J3 is the P4 board's VCC_5V rail, so close it only when the target should power the KVM, and never with both sides powered. 0.5 A matches a USB 2.0 port's limit.

## Layout

- Each opto channel is a horizontal lane from J1 to the opto, then parallel 45-degree lanes on the target side down to J2.
- Isolation barrier: the strip between the opto pin rows. `atx-opto.kicad_dru` enforces 5 mm between the KVM and TARGET net classes; the USB class is exempt.
- P4 GND is a pour on the back copper, KVM side only. All tracks are on the front.
- U2 is turned 180 degrees from U1/U3 so each LED-side pin faces its own side of the barrier.
- R3 sits in the LED lane; PLED- passes between its pads, which is the one 90-degree jog on the board. A cleaner variant swaps the LED pair on J2 (see below).

## Building it

- Fab: upload `atx-opto-rev2-gerbers.zip` (the contents of `fab/`). 2 layers, 1.6 mm, any finish. Min track 0.4 mm, min clearance 0.25 mm.
- Parts: `docs/bom.csv` lists the full build. Fit only what you need: see [docs/build-variants.md](../docs/build-variants.md). The usual full build is U1, U2, R1, R2, R3, J1-J4, SW1, with U3, R4, R5 added for reset. 5% carbon-film resistors are fine.
- Drills: 14 x 0.5 (PicoBlade), 10 x 0.7 (resistors), 15 x 0.8 (optos 12, switch pins 3), 4 x 1.0 (J4), 2 x 1.25 (switch legs); 3 x 2.7 unplated.
- PicoBlade pads are 0.8 x 1.3 mm with 0.5 mm drills; check your fab accepts that.
- Mating plugs: PicoBlade 51021 housings with crimp terminals; confirm the part numbers when ordering.
- Stack: HDMI-to-CSI adapter above, parts facing up, same orientation, 8-10 mm standoffs on three corners.

## What was checked

| Check | Result |
|---|---|
| Schematic netlist against the intended circuit | Match (18 nets, 42 pins) |
| Board nets | Taken from the schematic netlist |
| KiCad DRC with the 5 mm barrier rule | 0 violations, 0 unconnected (`docs/drc-report.txt`); silk-to-edge check disabled because connector body silk sits at the edge by design |
| Barrier rule live | Tightened to 7 mm on the real board it flags 52 items |
| Drill files | Counts above match the BOM |

Built and tested: power press, power-LED sense and reset all work ([build log](BUILD-LOG.md)). High-speed USB signal integrity has not been measured.

**Known issue:** the mounting-hole pattern is mirrored left to right against the HDMI-to-CSI adapter for the intended stacking direction. Turning the board 180 degrees should line it up; rev 3 fixes it in the layout.

## Open items

- **SW1 footprint:** pins (2 mm pitch, 0.8 mm holes) are from the listing; the mounting-leg span (8.2 mm) and 1.25 mm holes are from a partly legible C&K drawing, and the knob direction is unknown. Caliper the real part before ordering boards.
- **J4 position** is estimated from a photo; measure the breakout's pad-to-edge distance (target 2.1 mm).
- **Mounting holes** are drawn at 2.7 mm from the Waveshare adapter's HC100F outline drawing; verify. The 52Pi EP-0214 has not been checked against this pattern.
- **PicoBlade mating part numbers** and the J3 cable pin order are unverified.
- **Chassis LED in parallel with the sense opto:** a low-voltage chassis LED clamps the pair and by estimate leaves about 2 mA for the opto; re-run the sense gate with it connected.
- **Cable wiring:** check pair order with a meter before first use.

## Possible follow-ups

- Swap J2's LED pair (LED- above LED+) to remove the 90-degree jog; changes the cable order.
- Fit U3/R4/R5 by default.
- Status LEDs; SMD version; PC814 / photoMOS parts to remove the target-side polarity rules.

## Files

| Path | What |
|---|---|
| `atx-opto.kicad_pro/.kicad_sch/.kicad_pcb/.kicad_dru`, `fp-lib-table`, `footprints/` | KiCad project and the custom switch footprint |
| `fab/` | Gerbers, drill files, drill maps |
| `docs/` | Schematic PDF, board render, BOM, DRC report |
| `tools/` | Generators; `tools/build.sh` regenerates everything |
