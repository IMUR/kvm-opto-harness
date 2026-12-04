# Build variants: populate what you need

The PCB is a platform, not a fixed product. Every channel is independent, so you solder only the optos, resistors and connectors your setup uses and leave the rest of the footprints empty. An empty footprint does nothing.

## Pick your channels

Every footprint belongs to exactly one channel. The maps below are drawn from the KiCad boards, so they show the real positions:

![Rev 2 board map, footprints coloured by channel](img/board-map-rev2.svg)

<details>
<summary>Rev 1 board map</summary>

![Rev 1 board map, footprints coloured by channel](img/board-map-rev1.svg)

</details>



| You want | Optos | Resistors | KVM side (J1) | Target side (J2) |
|---|---|---|---|---|
| Power button only | U1 | R1, R2 | 2 pins: PWR, GND | 2 pins: PWR pair |
| Power button + power-LED sense | U1, U2 | R1, R2, R3 | 3 pins: PWR, GND, LED | 4 pins: PWR pair, LED pair |
| Power + sense + reset | U1, U2, U3 | R1 to R5 | all 4 pins | all 6 pins |
| USB pass-through (rev 2, add to any row) | | | J3 | J4, plus SW1 if you want switchable 5 V |

The pin order was chosen so that each of these is one contiguous run of pins: the sense pins sit in the middle, between power and reset. That means a shorter header of the same pitch drops into the same footprint. A 3-pin PicoBlade header in the PWR/GND/LED holes of J1, a 4-pin one in the PWR and LED holes of J2. You can also solder wires straight into the holes.

Which holes those are:

| | J1 (same on both revisions) | J2 on rev 1 | J2 on rev 2 |
|---|---|---|---|
| Power only | pins 1-2 | pins 1-2 | pins 5-6 |
| Power + sense | pins 1-3 | pins 1-4 | pins 3-6 |
| Everything | pins 1-4 | pins 1-6 | pins 1-6 |

On both boards these are the pins nearest the top edge. Rev 2 numbers J2 from the bottom, which is why its numbers differ.

Shorter PicoBlade headers, same families as the BOM (confirm part numbers when ordering): right-angle 53048-0210 / -0310 / -0410 for rev 2, vertical 53047-0210 / -0310 / -0410 for rev 1.

## Things to keep in mind

- **Keep R2 whenever U1 is fitted** (and R5 with U3). It is what stops a rebooting KVM from pressing the button.
- **No U2: turn off power-LED sensing in the firmware.** With nothing driving it, the input just sits at its pull-up level and always reports the target as off.
- **USB section is separate from the opto section.** Fit all of J3/J4/SW1 or none of it. Without SW1 the 5 V lane is simply open, which is the same as the switch left OFF: data still passes.
- Skipping parts does not change the isolation. The first-power-up checks still apply to whatever you did fit.

## Two example builds

### ESP32-P4-WIFI6-POE-ETH managing a Raspberry Pi (the author's)

The POE-ETH board has its own USB-A port that goes straight to the target, so the USB section stays empty. No reset channel.

- Fit: U1, U2, R1, R2, R3
- J1: 3-pin header (PWR, GND, LED)
- J2: 4-pin header (PWR pair, LED pair)
- Leave empty: U3, R4, R5, J3, J4, SW1
- Wiring to the Pi: [wiring.md](wiring.md#a-raspberry-pi-5-as-the-target)

Seven parts on the board.

### ESP32-P4-ETH (or -WIFI6) managing an ATX PC

These boards bring USB out on a 4-pin header, so the whole of rev 2 earns its place: one stack, with the ATX lead and the USB cable both leaving from the harness.

- Fit: U1, U2, R1, R2, R3, J1, J2, J3, J4 with the USB-C breakout, SW1
- Add U3, R4, R5 if you want remote reset
- Wiring: [wiring.md](wiring.md)
