# kvm-opto-harness

An opto-isolated ATX front-panel interface for DIY IP-KVMs: it lets the KVM press the target PC's power button and read its power LED without any electrical connection between the two machines. Rev 2 also carries a switched USB pass-through and stacks under an HDMI-to-CSI capture board.

Built for [ESP-KVM](https://github.com/espkvm/espkvm) on an ESP32-P4, and it should suit any 3.3 V KVM with spare GPIO, including a DIY [PiKVM](https://docs.pikvm.org/). Free to use, change and build. Critique is the point of publishing it: see [Review wanted](#review-wanted).

| Rev 2 (current) | Rev 1 |
|---|---|
| ![rev 2](rev2/docs/atx-opto-board.png) | ![rev 1](rev1/docs/atx-opto-board.png) |
| 45 x 30 mm, right-angle connectors, USB pass-through | 57 x 41 mm, vertical connectors, ATX only |

## Status: read this first

- **The circuit is proven, the PCBs are not.** The two-opto circuit was built as a hand-wired harness and measured on real hardware. Neither PCB revision has been fabricated or powered yet.
- Both boards pass KiCad DRC, including a custom rule that keeps 5 mm between the KVM side and the target side, and each board's netlist is checked against the intended circuit by script.
- Rev 2 has three dimensions that were estimated and need a caliper check before you order. They are listed in [rev2/README.md](rev2/README.md#open-items).

If you build one, please open an issue with what you found. A photo and a line saying "works on board X" is useful.

## What it does

| Channel | Direction | How |
|---|---|---|
| Power button | KVM -> target | GPIO -> 390 ohm -> PC817. The opto's transistor shorts the PWR_SW pair, like a finger on the button. A 10 k pull-down keeps it released while the KVM boots. |
| Power-LED sense | target -> KVM | The motherboard's PLED pair drives a second PC817 through 390 ohm. Its transistor pulls a KVM GPIO low when the target is on. |
| Reset | KVM -> target | Same as the power button. Footprints are on the board, parts are not fitted by default. |
| USB (rev 2) | straight through | D+, D-, GND pass through. 5 V goes through a slide switch that ships OFF. **Not isolated.** |

```
   KVM side (3.3 V logic)        | 5 mm gap |      target side (floating)
                                 |          |
 PWR --+--[390]-->|--+           |          |      +-- PWR_SW +  (idles high)
       |         U1  |           |    U1    |    |/
     [10k]           |           |          |    |\
       |             |           |          |      +-- PWR_SW -
 GND --+-------------+--+        |          |
                        |        |          |
 LED ----------------+  |        |    U2    |  PLED + --[390]-->|--+
                     |/          |          |                  U2  |
                     |\          |          |  PLED - -------------+
                       +- GND    |          |
```

Why optos and not a transistor or a direct wire: the KVM and the target usually run from different supplies. A shared ground through the front-panel header invites ground loops and back-feeding through pins you did not plan for. With optos, the only things crossing the board are light and (on rev 2) the USB cable you would have plugged in anyway.

## Which revision

| | Rev 1 | Rev 2 |
|---|---|---|
| Size | 57.15 x 40.64 mm, four M3 holes | 45 x 30 mm, three M2.5 holes on the Waveshare HC100F HDMI-to-CSI board's pattern |
| KVM connector | PicoBlade 1x4, vertical | PicoBlade 1x4, right-angle |
| Target connector | PicoBlade 1x6, vertical | PicoBlade 1x6, right-angle (pin numbering reversed, see its README) |
| USB pass-through | no | yes: PicoBlade in, USB-C breakout out, 5 V switch |
| Risk | Simplest board, nothing estimated | Three estimated dimensions to verify |

Pick rev 1 if you only want power control and the least to go wrong. Pick rev 2 if you want one tidy stack with the capture board and the USB cable routed through it.

## Using it

1. Order the board: upload the Gerber zip in the revision folder to any PCB fab (2 layers, 1.6 mm).
2. Buy the parts in that revision's `docs/bom.csv`. Everything is through-hole.
3. Make the cable: [docs/wiring.md](docs/wiring.md).
4. Do the meter checks before connecting both machines: [docs/first-power-up.md](docs/first-power-up.md).

Firmware side: [docs/wiring.md](docs/wiring.md#kvm-side) has the pin mapping for ESP-KVM and the default PiKVM GPIOs.

## Review wanted

Things I would most like a second pair of eyes on:

- **PiKVM use.** Designed and measured with an ESP32-P4. The mapping to PiKVM's ATX GPIOs is on paper only. In particular the sense output is active low and needs a pull-up.
- **Chassis LED in parallel with the sense opto.** With the case LED still connected, it shares current with the opto. Estimated to leave about 2 mA for the opto, not measured.
- **Motherboards that drive PLED at 3.3 V or with a large series resistor.** 390 ohm may leave too little current.
- **USB pass-through at high speed** through a 2.54 mm header and a hand-soldered breakout (rev 2). Fine on paper for keyboard and mouse, untested.
- **Footprints** for the slide switch and the PicoBlade right-angle headers (rev 2).
- Anything in [docs/design-notes.md](docs/design-notes.md) you think is wrong.

Open an issue for any of it. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Repository layout

| Path | What |
|---|---|
| `rev1/`, `rev2/` | One self-contained KiCad 7 project per revision (opens in KiCad 8 and 9), with `fab/` Gerbers and drills, a ready-to-upload Gerber zip, `docs/` (schematic PDF, render, BOM, DRC report) and `tools/` |
| `docs/wiring.md` | Cable, front-panel header, KVM pin mapping |
| `docs/first-power-up.md` | Meter checks before first use |
| `docs/design-notes.md` | Why the circuit and layout are the way they are |

The schematic and board in each revision are generated by the Python scripts in `tools/` (`tools/build.sh` regenerates everything, needs KiCad 7+ with `kicad-cli`). You can also just open the `.kicad_pcb` and edit by hand.

## Safety

This connects to a PC's low-voltage front-panel header only. It does not touch mains or the ATX power connector. You are still wiring into someone's motherboard: check polarity with a meter, and do not skip [first power-up](docs/first-power-up.md). No warranty.

## License

Copyright 2026 IMUR.

Licensed under the [CERN Open Hardware Licence Version 2 - Permissive](LICENSE) (CERN-OHL-P v2). You may use, modify, manufacture and distribute this design, commercially or not, provided the notices are kept. It is provided as is, without warranty. This covers the hardware design files, the documentation and the scripts in this repository.
