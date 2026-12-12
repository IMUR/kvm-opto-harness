# kvm-opto-harness

**An isolated ATX power-control board for [ESP-KVM](https://github.com/espkvm/espkvm).** It lets the ESP32-P4 press the target PC's power button and read its power LED, with no electrical connection between the two machines.

| Rev 2 (current) | Rev 1 |
|---|---|
| ![rev 2](rev2/docs/photos/rev2-assembled.jpg) | ![rev 1](rev1/docs/photos/rev1-assembled.jpg) |
| 45 x 30 mm, stacks under the capture board, USB pass-through. [Build log](rev2/BUILD-LOG.md) | 57 x 41 mm, ATX only. [Build log](rev1/BUILD-LOG.md) |

## At a glance

| | |
|---|---|
| **Built for** | ESP-KVM on a Waveshare ESP32-P4 ([hardware list](#reference-hardware)). Should suit any 3.3 V KVM, PiKVM included, but that is untested |
| **Does** | Presses power (and optionally reset). Reads the power LED. Rev 2: passes USB through, with a 5 V switch |
| **Isolation** | PC817 optocouplers. The KVM and the target never share a ground |
| **Parts** | 1 to 3 PC817s, 2 to 5 resistors, PicoBlade headers. All through-hole. [Fit only what you need](#populate-what-you-need) |
| **Status** | ✅ Rev 1 and rev 2 built and working: power press, power-LED sense and reset. Rev 2's holes are mirrored for stacking (see its [build log](rev2/BUILD-LOG.md)). 🛠️ [Rev 3 VB](rev3vb/README.md), an all-SMD version with indicator LEDs and an on-board USB-C, is laid out but not yet ordered |
| **Licence** | Free: [CERN-OHL-P v2](LICENSE) |
| **Made by** | A person and an AI assistant. [Who decided what](HUMAN-AI-DECISIONS.md) |

**Jump to:** [Build it](#build-it) · [Wiring](docs/wiring.md) · [Parts](docs/sourcing.md) · [First power-up](docs/first-power-up.md) · [Design notes](docs/design-notes.md) · [Review wanted](#review-wanted)

## Why not the PC817 module ESP-KVM suggests?

ESP-KVM's docs suggest [generic PC817 modules](https://espkvm.io/modules/pc817/) with screw terminals. That works, and it is the quickest route. This board is for a tidier, single-board build:

| | Generic PC817 modules | This board |
|---|---|---|
| Boards | Two: one for power and reset, one for LED sense | One |
| Power-LED sense | Stock input resistor (about 1 kΩ) is sized for logic drive; ESP-KVM suggests swapping it if the reading jumps around | Designed in from the start, sized for motherboard LED current |
| P4 boot | Depends on the module | 10 kΩ pull-down holds the button released while the P4 boots or flashes |
| Wiring | Screw terminals, loose wires | Keyed PicoBlade plugs; a Y-cable keeps the case button working |
| Mounting | Loose in the case | Stacks under the HDMI-to-CSI adapter (rev 2) |
| USB | Separate cable | Optional pass-through with a 5 V switch (rev 2) |
| Tested | ESP-KVM's page says it was written from the datasheet, not yet run on one | Rev 1 and rev 2 boards built and working on all three channels |

Already have a module that works? Keep it. Nothing here needs different firmware.

## What it does

![How the harness connects an ESP-KVM to the target PC](docs/img/system.svg)

| Channel | Direction | In one line |
|---|---|---|
| Power button | P4 → target | GPIO high lights the opto; its transistor shorts PWR_SW like a finger on the button |
| Power-LED sense | target → P4 | The motherboard's LED current lights a second opto; the P4 pin reads low when the target is on |
| Reset (optional) | P4 → target | Same as the power button |
| USB (rev 2) | straight through | D+, D−, G pass through; 5 V goes through a switch that ships OFF. **Not isolated** |

![Circuit: power button, power-LED sense, optional reset, and the rev 2 USB pass-through](docs/img/circuit.svg)

Full schematics: [rev 2](rev2/docs/atx-opto-schematic.png) · [rev 1](rev1/docs/atx-opto-schematic.png) (PDFs next to them).

## Populate what you need

Every channel is independent. Solder only what your setup uses.

| Setup | Solder |
|---|---|
| P4-WIFI6-POE-ETH managing a Raspberry Pi (the author's) | 2 optos, 3 resistors, a 3-pin header (P4 side), a 4-pin header (Pi side). No USB, switch or reset |
| P4-ETH or P4-WIFI6 managing an ATX PC | Everything, reset optional |
| Just a remote power button | 1 opto, 2 resistors, two 2-pin headers |

![Rev 2 board map, footprints coloured by channel](docs/img/board-map-rev2.svg)

Shorter headers drop into the same footprints. Details: [docs/build-variants.md](docs/build-variants.md).

## Which revision

| | Rev 1 | Rev 2 |
|---|---|---|
| Size | 57 x 41 mm, four M3 holes | 45 x 30 mm, three M2.5 holes matching the capture board |
| Connectors | Vertical PicoBlade | Right-angle PicoBlade |
| USB pass-through | No | Yes |
| Risk | Lowest: nothing estimated | Three dimensions to check with calipers first ([list](rev2/README.md#open-items)) |

## Build it

1. **Order the PCB.** Upload the Gerber zip from `rev1/` or `rev2/` to any fab (2 layers, 1.6 mm).
2. **Buy parts** for the channels you want: [docs/sourcing.md](docs/sourcing.md).
3. **Make the cable:** [docs/wiring.md](docs/wiring.md).
4. **Meter checks before connecting both machines:** [docs/first-power-up.md](docs/first-power-up.md).
5. **Firmware:** set the pins and polarity in ESP-KVM, then enable ATX control ([pin table](docs/wiring.md#kvm-side)).

## Reference hardware

What the author builds with. The three P4 boards are on ESP-KVM's tested list.

| Part | Role | Note |
|---|---|---|
| [Waveshare ESP32-P4-WIFI6](https://docs.waveshare.com/ESP32-P4-WIFI6) | KVM | 4-pin USB header fits rev 2's J3 |
| [Waveshare ESP32-P4-ETH](https://docs.waveshare.com/ESP32-P4-ETH) | KVM | Same header; ESP-KVM's default board |
| [Waveshare ESP32-P4-WIFI6-POE-ETH](https://docs.waveshare.com/ESP32-P4-WIFI6-POE-ETH) | KVM | Own USB-A port to the target; leave the harness USB section empty |
| [Waveshare HDMI to CSI Adapter](https://www.waveshare.com/wiki/HDMI_to_CSI_Adapter) | Capture | Rev 2's outline and holes come from its drawing |
| [52Pi EP-0214](https://wiki.52pi.com/index.php?title=EP-0214) | Capture | Same chip; fit against rev 2 **not verified** |

## Review wanted

Critique is the point of publishing this. Most wanted:

- **PLED current.** Is 390 Ω right for motherboards that drive the LED weakly, or with the case LED still connected (estimated about 2 mA left for the opto)? ESP-KVM suggests 220 to 330 Ω for modules that read unreliably.
- **PiKVM and other KVMs.** Mapping is on paper only; the sense output is active low and needs a pull-up.
- **USB.** High-speed through a header and hand-soldered breakout; CC resistors for C-to-C cables.
- **Rev 2 footprints:** the slide switch and right-angle PicoBlades. **EP-0214 fit.**
- **Rev 3 VB (preliminary):** the SMD slide switch footprint and rating, the LM66100 ideal diode, the 0.5 mm-pitch USB-C routing, and the [open items](rev3vb/README.md#open-items-before-ordering).
- Anything in [docs/design-notes.md](docs/design-notes.md).

Open an issue ([CONTRIBUTING.md](CONTRIBUTING.md)). Build reports, even "works on board X" with a photo, are very welcome.

<details>
<summary><b>Repository layout</b></summary>

| Path | What |
|---|---|
| `HUMAN-AI-DECISIONS.md` | Who decided what, with charts (data in `docs/human-ai-decisions.csv`) |
| `rev1/`, `rev2/`, `rev3vb/` | Self-contained KiCad 7 projects (open in 8 and 9): `fab/` Gerbers and drills, a ready Gerber zip, `docs/` (schematic, render, BOM, DRC report), `tools/` |
| `docs/build-variants.md` | Which parts to fit for which setup |
| `docs/sourcing.md` | Part numbers, where to buy, PicoBlade naming, crimping |
| `docs/wiring.md` | Cable, front-panel header, KVM pin mapping |
| `docs/first-power-up.md` | Meter checks before first use |
| `docs/design-notes.md` | Why the circuit and layout are the way they are |
| `docs/img/` | Diagrams, generated by `docs/img/make_diagrams.py` |

Each revision's schematic and board are generated by its `tools/build.sh` (needs KiCad 7+). Editing the KiCad files by hand works too.

</details>

## Safety and licence

Low-voltage front-panel header only: no mains, no ATX power connector. Check polarity with a meter and do the [first power-up](docs/first-power-up.md) checks. No warranty.

Copyright 2026 IMUR. Licensed under the [CERN Open Hardware Licence v2, Permissive](LICENSE): use, modify, make and sell, commercially or not, keeping the notices. Covers the design files, documentation and scripts.
