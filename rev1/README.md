# Rev 1: 57 x 41 mm, ATX only

Marked "rA" on the silkscreen and "Rev A" in the title block. Project overview, wiring and first-power-up checks are in the [top-level README](../README.md) and [docs](../docs/).

PCB form of the original hand-wired KVM-to-ATX opto harness ("the harness" below), which was built and measured first: two PC817s, three 1/8 W resistors, two PicoBlade headers. A third channel (reset) is laid out but not fitted. No LEDs.

- Board: 57.15 x 40.64 mm (2.25 x 1.60 in), 2 layers, 1.6 mm, all through-hole
- Four M3 holes on a 50.15 x 33.64 mm pattern
- Files are KiCad 7 format; KiCad 8 and 9 open them directly

![board](docs/atx-opto-board.png)

Built and working on all three channels, first time: see the [build log](BUILD-LOG.md).

## Circuit

Unchanged from the harness.

| Channel | Direction | Parts | Path |
|---|---|---|---|
| Power button | P4 -> target | U1, R1 390, R2 10k | J1 PWR -> R1 -> U1 LED -> P4 GND; R2 from PWR to P4 GND; U1 collector/emitter -> J2 pins 1/2 |
| Power-LED sense | target -> P4 | U2, R3 390 | J2 pin 3 -> R3 -> U2 LED -> J2 pin 4; U2 collector -> J1 LED, emitter -> P4 GND |
| Reset (not fitted) | P4 -> target | U3, R4 390, R5 10k | Same shape as the power button, on J1 RST and J2 pins 5/6 |

No pull-up on LED; no other values; no component links the two sides except the optos.

## Connectors

**J1, KVM side** (Molex PicoBlade 1x4, left edge, top to bottom):

| Pin | Silk | Firmware default | Note |
|---|---|---|---|
| 1 | PWR | GPIO 21 | High = press |
| 2 | GND | P4 GND | The only P4 ground on the board |
| 3 | LED | GPIO 22 | Low = target on; internal pull-up only |
| 4 | RST | GPIO 20 | Dead end until U3/R4/R5 are fitted |

**J2, motherboard side** (Molex PicoBlade 1x6, right edge, top to bottom). Pins run in + / - pairs:

| Pin | Net | Pair |
|---|---|---|
| 1 | PWR_SW + | Power switch (opto collector: the pin that idles high, about 3.3 V in soft-off) |
| 2 | PWR_SW - | |
| 3 | PLED + | Power LED (the LED rail side) |
| 4 | PLED - | |
| 5 | RST_SW + | Reset (pass-through only until the channel is fitted) |
| 6 | RST_SW - | |

Cable: a PicoBlade 1x6 plug breaking out into three 2-pin pairs, each pair ending in two 2.54 mm legs, wired pin-for-pin (+ to + on both legs). One leg goes to the motherboard front-panel header, the other takes the chassis plug that the board displaced, so the case button and LED keep working. There is no pass-through on the board itself.

### Motherboard front-panel header

| J2 pair | Front panel |
|---|---|
| 1, 2 | PWR_SW +, - |
| 3, 4 | PLED +, - |
| 5, 6 | RESET_SW +, - |

On an ASUS-style 20-pin header: pins 1/2 go to header pins 6 and 8, pins 3/4 to header pins 2 and 4.

Unchanged from the harness: no wire from P4 GND to any front-panel pin. +5V is not used: it is JF1 pin 7 on the Supermicro header and pin 12 on the ASUS header.

### Raspberry Pi 5

| Board | Pi 5 |
|---|---|
| J2 pins 1, 2 | Pi J2 power-button pads: + to the pad that idles high, - to the other |
| J2 pin 3 | 3V3 (header pin 1) |
| J2 pin 4 | GND (any header ground) |

The Pi 5 keeps its 3.3 V rail up after shutdown unless `POWER_OFF_ON_HALT=1` is set in the bootloader config, so without that setting LED would read "on" for a halted Pi. Source: https://www.jeffgeerling.com/blog/2023/reducing-raspberry-pi-5s-power-consumption-140x/

## Layout

- Each channel is one horizontal lane from J1 on the left edge to the opto, then a 45-degree fan-out on the target side down to its pair of J2 pins.
- The isolation barrier is the strip between the opto pin rows. A custom design rule (`atx-opto.kicad_dru`, 5 mm minimum between the KVM and TARGET net classes) makes KiCad's DRC fail if an edit ever closes that gap.
- P4 GND is a pour on the back copper, KVM side only. All signal tracks are on the front. The target side has no pour and no shared return: PWR-, LED- and RST- are three separate nets.
- U2 is turned 180 degrees from U1 and U3, so that every LED-side pin faces its own side of the barrier. The silkscreen arrows above each opto show signal direction.
- R3 stands across both LED lanes and carries + over the - track, so J2 keeps + on pins 1, 3, 5.

## Building it

- Fab: upload `atx-opto-rev1-gerbers.zip` (the contents of `fab/`). 2 layers, 1.6 mm, any finish. Minimum track 0.5 mm, minimum clearance 0.3 mm.
- Parts: `docs/bom.csv`. Fit only what you need: see [docs/build-variants.md](../docs/build-variants.md). The usual build is U1, U2, R1, R2, R3, J1, J2, with U3, R4, R5 added for reset.
- PicoBlade through-hole pads are 0.8 x 1.3 mm with 0.5 mm drills (0.15 mm annular ring on the narrow axis). Check your fab accepts that.
- Mating plugs are PicoBlade 51021 receptacle housings (-0400 for J1, -0600 for J2) with crimp terminals. Confirm the part numbers when you order.
- Do the meter checks in [docs/first-power-up.md](../docs/first-power-up.md) before first use.

## What was checked

| Check | Result |
|---|---|
| Schematic netlist against the intended circuit (13 nets, 32 pins) | Match |
| Board nets | Taken from the schematic netlist, not typed separately |
| KiCad DRC including the 5 mm barrier rule | 0 violations, 0 unconnected (`docs/drc-report.txt`) |
| Gerbers re-read | Outline 57.15 x 40.64 mm on the cut centreline; 32 plated holes (10 x 0.5 mm PicoBlade, 10 x 0.7 mm resistor, 12 x 0.8 mm opto); 4 x 3.2 mm unplated |

Not checked: nothing here has been built or powered. The electrical verification is the harness's; this board has the same netlist. Negative test on this layout: a target-net stub pushed toward the KVM side is caught by the 5 mm barrier rule.

## Not verified on this board

- **Chassis LED in parallel with the sense opto.** With the lead in use, a chassis LED on the second leg shares the motherboard's LED current with R3 + U2. A low-voltage LED (red or green, about 2 V) clamps the pair and by my estimate leaves only about 2 mA for the opto. That should still pull LED_SENSE low against the internal pull-up, but it is an estimate and the harness was measured without a chassis LED. Repeat the power-LED check in [docs/first-power-up.md](../docs/first-power-up.md) with the chassis LED connected.
- **Lead wiring.** A cable wired out of order puts + and - on the wrong motherboard pins. Check pair order with a meter before first use.

## Proposals, not in this revision

- **Status LEDs.** A power-press LED from GPIO21 to GND, and a firmware-driven STAT pin on J1.
- **SMD.** Smaller board, but hand-soldering PicoBlade SMD and SOP-4 optos is fiddly.
- **Polarity-free target side.** A PC814 (AC-input opto) for U2 and a DIP-4 photoMOS relay for U1/U3 share the PC817 pin layout and would remove both polarity rules on the target side. Different parts from the verified build; check the datasheets and re-run the gates before relying on it.

## Files

| Path | What |
|---|---|
| `atx-opto.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, `.kicad_dru` | KiCad project |
| `fab/` | Gerbers, drill files, drill maps |
| `docs/` | Schematic PDF, board render, BOM, DRC report |
| `tools/` | Scripts that generated the schematic and board; `tools/build.sh` regenerates everything |
