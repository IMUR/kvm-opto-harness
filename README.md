# kvm-opto-harness

**An ATX power-control board for [ESP-KVM](https://github.com/espkvm/espkvm).**

ESP-KVM turns an ESP32-P4 and an HDMI-to-CSI adapter into a browser IP-KVM. Its power and reset control needs an optocoupler or relay between the P4 and the target PC's front-panel header. This board is that stage as a proper PCB, with power-LED sensing added: the P4 can press the target's power button and read its power LED with no electrical connection between the two machines. Rev 2 also carries a switched USB pass-through and stacks under the HDMI-to-CSI adapter.

It is designed, measured and documented around ESP-KVM on the [hardware below](#reference-hardware). Nothing in the circuit is ESP-specific, so it should serve any 3.3 V controller that needs isolated ATX control, a DIY [PiKVM](https://docs.pikvm.org/) included, but those uses are untested.

Free to use, change and build. Critique is the point of publishing it: see [Review wanted](#review-wanted).

The design was worked out by a person and an AI assistant together. [docs/human-ai-decisions.md](docs/human-ai-decisions.md) records which decisions came from whom, so you can weigh them accordingly.

| Rev 2 (current) | Rev 1 |
|---|---|
| ![rev 2](rev2/docs/atx-opto-board.png) | ![rev 1](rev1/docs/atx-opto-board.png) |
| 45 x 30 mm, right-angle connectors, USB pass-through | 57 x 41 mm, vertical connectors, ATX only |

## Status: read this first

- **The circuit is proven, the PCBs are not.** The two-opto circuit was built as a hand-wired harness and measured on real hardware. Neither PCB revision has been fabricated or powered yet.
- Both boards pass KiCad DRC, including a custom rule that keeps 5 mm between the KVM side and the target side, and each board's netlist is checked against the intended circuit by script.
- Rev 2 has three dimensions that were estimated and need a caliper check before you order. They are listed in [rev2/README.md](rev2/README.md#open-items).

If you build one, please open an issue with what you found. A photo and a line saying "works on board X" is useful.

## Reference hardware

What the author builds with. All three P4 boards are on ESP-KVM's tested-boards list.

| Part | Role | Notes for this harness |
|---|---|---|
| [Waveshare ESP32-P4-WIFI6](https://docs.waveshare.com/ESP32-P4-WIFI6) | KVM | Has the 4-pin MX1.25 USB header that rev 2's J3 cable plugs into |
| [Waveshare ESP32-P4-ETH](https://docs.waveshare.com/ESP32-P4-ETH) | KVM | Same 4-pin MX1.25 USB header. ESP-KVM's default board |
| [Waveshare ESP32-P4-WIFI6-POE-ETH](https://docs.waveshare.com/ESP32-P4-WIFI6-POE-ETH) | KVM | Has its own USB-A port for a direct cable to the target, so the harness's USB section is left unpopulated |
| [Waveshare HDMI to CSI Adapter](https://www.waveshare.com/wiki/HDMI_to_CSI_Adapter) (TC358743XBG) | Video capture | Rev 2's 45 x 30 mm outline and hole pattern were taken from this adapter's outline drawing (HC100F) |
| [52Pi EP-0214](https://wiki.52pi.com/index.php?title=EP-0214) (TC358743XBG) | Video capture | Same chip. Its outline and hole positions are **not verified** against rev 2: measure before relying on the stack |

ATX control uses up to three GPIOs and one ground on any of the P4 boards. Only the USB pass-through and the stacking depend on which boards you have.

## Populate what you need

The PCB is a platform: every channel is independent, and you solder only what your setup uses.

| Example | What gets soldered |
|---|---|
| P4-WIFI6-POE-ETH managing a Raspberry Pi (the author's) | Two optos, three resistors, a 3-pin header on the P4 side, a 4-pin header on the Pi side. No USB, no switch, no reset |
| P4-ETH or P4-WIFI6 managing an ATX PC | Everything: both optos (reset optional), all four connectors, the USB-C breakout and the 5 V switch |
| Just a remote power button | One opto, two resistors, two 2-pin headers |

The pin order keeps every useful subset on adjacent pins, so shorter headers drop into the same footprints. Details and part lists: [docs/build-variants.md](docs/build-variants.md).

## What it does

| Channel | Direction | How |
|---|---|---|
| Power button | KVM -> target | GPIO -> 390 ohm -> PC817. The opto's transistor shorts the PWR_SW pair, like a finger on the button. A 10 k pull-down keeps it released while the KVM boots. |
| Power-LED sense | target -> KVM | The motherboard's PLED pair drives a second PC817 through 390 ohm. Its transistor pulls a KVM GPIO low when the target is on. |
| Reset | KVM -> target | Same as the power button. Fit it if you want it. |
| USB (rev 2) | straight through | D+, D-, GND pass through. 5 V goes through a slide switch that ships OFF. **Not isolated.** |

![Circuit: the power-button and power-LED channels across the isolation gap](docs/img/circuit.svg)

Full schematics: [rev 2](rev2/docs/atx-opto-schematic.png) ([PDF](rev2/docs/atx-opto-schematic.pdf)), [rev 1](rev1/docs/atx-opto-schematic.png) ([PDF](rev1/docs/atx-opto-schematic.pdf)).

Where it sits in an ESP-KVM build:

```mermaid
flowchart LR
    subgraph KVM["ESP-KVM"]
        P4["ESP32-P4 board"]
        CAP["HDMI-to-CSI adapter"]
    end
    subgraph H["kvm-opto-harness"]
        OPTO["Optos U1-U3"]
        USB["USB pass-through (rev 2)"]
    end
    subgraph T["Target PC"]
        FP["Front-panel header"]
        CASE["Case button and LED"]
        HDMI["HDMI out"]
        PORT["USB port"]
    end
    P4 -- "J1: PWR, GND, LED, RST" --> OPTO
    OPTO -- "J2: PWR_SW, PLED, RESET_SW" --> FP
    CASE -. "case plugs move to the cable's second legs" .-> FP
    P4 -- "J3: 4-pin USB header" --> USB
    USB -- "J4: USB-C breakout" --> PORT
    HDMI --> CAP
    CAP -- "CSI ribbon" --> P4
```

Why optos and not a transistor or a direct wire: the KVM and the target usually run from different supplies. A shared ground through the front-panel header invites ground loops and back-feeding through pins you did not plan for. With optos, the only things crossing the board are light and (on rev 2) the USB cable you would have plugged in anyway.

## Which revision

| | Rev 1 | Rev 2 |
|---|---|---|
| Size | 57.15 x 40.64 mm, four M3 holes | 45 x 30 mm, three M2.5 holes on the Waveshare HDMI to CSI Adapter's pattern |
| KVM connector | PicoBlade 1x4, vertical | PicoBlade 1x4, right-angle |
| Target connector | PicoBlade 1x6, vertical | PicoBlade 1x6, right-angle (pin numbering reversed, see its README) |
| USB pass-through | no | yes: PicoBlade in, USB-C breakout out, 5 V switch |
| Risk | Simplest board, nothing estimated | Three estimated dimensions to verify |

Pick rev 1 if you only want power control and the least to go wrong. Pick rev 2 if you want one tidy stack with the capture board and the USB cable routed through it.

## Using it

1. Order the board: upload the Gerber zip in the revision folder to any PCB fab (2 layers, 1.6 mm).
2. Decide which channels you need ([docs/build-variants.md](docs/build-variants.md)) and buy those parts: part numbers, distributor links and search terms are in [docs/sourcing.md](docs/sourcing.md). Everything is through-hole.
3. Make the cable: [docs/wiring.md](docs/wiring.md).
4. Do the meter checks before connecting both machines: [docs/first-power-up.md](docs/first-power-up.md).

Firmware side: [docs/wiring.md](docs/wiring.md#kvm-side) has the pin mapping for ESP-KVM, plus PiKVM's default GPIOs for anyone trying it there.

## Review wanted

Things I would most like a second pair of eyes on:

- **Use outside ESP-KVM, PiKVM in particular.** Designed and measured with ESP-KVM on an ESP32-P4. The mapping to PiKVM's ATX GPIOs is on paper only. In particular the sense output is active low and needs a pull-up.
- **Chassis LED in parallel with the sense opto.** With the case LED still connected, it shares current with the opto. Estimated to leave about 2 mA for the opto, not measured.
- **Motherboards that drive PLED at 3.3 V or with a large series resistor.** 390 ohm may leave too little current.
- **USB pass-through at high speed** through a 2.54 mm header and a hand-soldered breakout (rev 2). Fine on paper for keyboard and mouse, untested.
- **52Pi EP-0214 fit.** Whether its outline and holes match rev 2, which was drawn from the Waveshare adapter.
- **USB-C breakout CC resistors.** Whether to require 5.1 kΩ CC pull-downs on the breakout, or put them on the harness, for C-to-C cables.
- **Footprints** for the slide switch and the PicoBlade right-angle headers (rev 2).
- Anything in [docs/design-notes.md](docs/design-notes.md) you think is wrong.

Open an issue for any of it. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Repository layout

| Path | What |
|---|---|
| `rev1/`, `rev2/` | One self-contained KiCad 7 project per revision (opens in KiCad 8 and 9), with `fab/` Gerbers and drills, a ready-to-upload Gerber zip, `docs/` (schematic PDF, render, BOM, DRC report) and `tools/` |
| `docs/build-variants.md` | Which parts to fit for which setup |
| `docs/sourcing.md` | Part numbers, where to buy, PicoBlade naming, crimping |
| `docs/human-ai-decisions.md` | Who decided what: the human/AI decision record for this design |
| `docs/wiring.md` | Cable, front-panel header, KVM pin mapping |
| `docs/first-power-up.md` | Meter checks before first use |
| `docs/design-notes.md` | Why the circuit and layout are the way they are |

The schematic and board in each revision are generated by the Python scripts in `tools/` (`tools/build.sh` regenerates everything, needs KiCad 7+ with `kicad-cli`). You can also just open the `.kicad_pcb` and edit by hand.

## Safety

This connects to a PC's low-voltage front-panel header only. It does not touch mains or the ATX power connector. You are still wiring into someone's motherboard: check polarity with a meter, and do not skip [first power-up](docs/first-power-up.md). No warranty.

## License

Copyright 2026 IMUR.

Licensed under the [CERN Open Hardware Licence Version 2 - Permissive](LICENSE) (CERN-OHL-P v2). You may use, modify, manufacture and distribute this design, commercially or not, provided the notices are kept. It is provided as is, without warranty. This covers the hardware design files, the documentation and the scripts in this repository.
