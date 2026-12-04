# Wiring

Pin tables for each board are in that revision's README. This page covers what is common to both.

## The rules

1. **One KVM ground.** Every KVM-side ground goes to the single GND pin on J1.
2. **No wire from KVM ground to any front-panel pin.** If you add one, the board no longer isolates anything.
3. **Collector to the pin that idles high.** On the PWR_SW (and RESET_SW) pair, one pin sits at about 3.3 V (sometimes 5 V) when the PC is in soft-off and the other is ground. The `+` pin of the harness goes to the high one.
4. **Sense anode toward the rail.** PLED `+` on the harness goes to the motherboard's PLED `+`.
5. **Set polarity in firmware first, enable ATX control second.** Otherwise the first thing the KVM does may be a power-button press.

## Target side: front-panel header

The motherboard's front-panel header has pairs for PWR_SW, RESET_SW and PLED (plus HDD LED, not used here). Pinouts differ between boards: use your motherboard manual, then confirm with a meter.

The harness sits **in parallel** with the case's own button and LED, so they keep working. The intended cable:

- one PicoBlade 1x6 plug into J2
- three 2-wire pairs out of it (power switch, power LED, reset)
- each pair ends in **two** 2.54 mm two-pin legs, wired pin for pin: one leg plugs onto the motherboard header, the other accepts the case plug that used to be there

There is no pass-through on the board itself; the Y is in the cable.

```mermaid
flowchart LR
    J2["J2 plug<br/>PicoBlade 1x6"] --> P1["PWR_SW pair"]
    J2 --> P2["PLED pair"]
    J2 --> P3["RESET_SW pair (if fitted)"]
    P1 --> L1a["leg A: onto motherboard header"]
    P1 --> L1b["leg B: case power-button plug"]
    P2 --> L2a["leg A: onto motherboard header"]
    P2 --> L2b["leg B: case power-LED plug"]
    P3 --> L3a["leg A: onto motherboard header"]
    P3 --> L3b["leg B: case reset plug"]
```

Each leg A and leg B in a pair are wired pin for pin, so the case button and the harness are in parallel.

Examples (check your own manual):

| Pair | ASUS-style 20-pin header | Supermicro JF1 |
|---|---|---|
| PWR_SW | pins 6 and 8 | see manual |
| PLED | pins 2 (+) and 4 (-) | see manual |
| +5 V | pin 12, **not used** | pin 7, **not used** |

J2 pin order is **different on rev 1 and rev 2** (rev 2 numbers from the bottom). Use the table in the revision README, not memory.

## KVM side

J1 is a PicoBlade 1x4: PWR, GND, LED, RST. The board is built for ESP-KVM; the PiKVM column is there for people who want to try it, and is untested.

| J1 | Meaning | ESP-KVM (author's build) | PiKVM default GPIO |
|---|---|---|---|
| PWR | drive high to press the power button | GPIO 21 | GPIO 23 |
| GND | KVM ground | GND | GND |
| LED | reads low when the target is on | GPIO 22, internal pull-up | GPIO 24 |
| RST | drive high to press reset (only if U3, R4, R5 are fitted) | GPIO 20 | GPIO 27 |

- ESP-KVM: pins and polarity are settings in the firmware. The numbers above are what the author's build uses, not a promise about your board's defaults.
- PiKVM: default GPIOs are from `kvmd/plugins/atx/gpio.py`. **Untested.** The LED output is an open collector: it needs a pull-up and reads inverted (low = on). Check how your kvmd ATX config handles input polarity and pull-ups before trusting the power state. PiKVM's HDD LED input has no counterpart on this board.
- Any other 3.3 V controller works the same way. At 5 V logic, R1 would pass about 10 mA instead of about 5 mA; still within a PC817's ratings, but untested.

## USB pass-through (rev 2 only)

- J3 takes a 4-wire cable from the KVM's USB header. Pin 1 at the top: V, D-, D+, G. This matches the 4-pin MX1.25 USB header on the Waveshare ESP32-P4-WIFI6 and ESP32-P4-ETH as measured by the author with the connector clips facing down. Confirm on yours before plugging in.
- The ESP32-P4-WIFI6-POE-ETH has its own USB-A port for a direct cable to the target, so with that board this whole section stays unpopulated (see [build-variants.md](build-variants.md)).
- J4 carries a small USB-C breakout (12 x 15 mm, pads marked V D- D+ G) soldered flat onto a straight header. A USB cable goes from there to the target.
- **SW1 switches only the 5 V wire and ships OFF.** On the Waveshare boards the header's V pin is the board's main 5 V rail. With SW1 ON, the target's USB port powers the KVM. Turn it ON only if that is the KVM's sole power source. Never ON while the KVM has its own supply (PoE, USB-C, barrel).
- USB is **not** isolated. D+, D-, and USB ground run straight through. USB ground is kept separate from the opto-side KVM ground on this board, but the two meet inside the KVM itself.

## A Raspberry Pi 5 as the target

The same board can power-cycle a Pi 5: PWR pair to the Pi's J2 power-button pads (`+` to the pad that idles high), PLED `+` to 3V3 (header pin 1), PLED `-` to any header ground. The Pi 5 keeps 3.3 V up after shutdown unless `POWER_OFF_ON_HALT=1` is set in the bootloader config, so without it the sense line reads "on" for a halted Pi.
