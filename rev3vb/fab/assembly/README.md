# Assembly files (PCBA)

Made by `tools/assembly.py` (run by `tools/build.sh`). Upload the Gerber zip as usual, then these.

| Fab | BOM | Placement |
|---|---|---|
| JLCPCB | `jlcpcb-bom.csv` (LCSC part numbers) | `jlcpcb-cpl.csv` |
| PCBWay | `pcbway-bom.csv` (manufacturer part numbers, LCSC as a cross-reference) | `pcbway-centroid.csv` |

- **24 parts placed**, top side only.
- **Not placed:** JP1 (solder jumper, left open). The holes are not parts.
- **SW1** is the G-Switch MK-12C02-G015 (1 A). Its placement uses the footprint origin (body centre), because all its pads sit to one side of the body.
- **J4 (USB-C)** has four through-hole shell tabs. JLCPCB lists the part for SMT assembly; PCBWay may quote it as SMD + THT.
- **Positions** are pad centres in mm from the board's lower-left corner, Y up. The four connectors' body centres differ from their KiCad origins (pin 1), so these files use the centres.
- **Rotations are KiCad's.** Check every part in the fab's placement preview before paying, especially the optos, CH213K, LEDs (polarity), PicoBlades and the USB-C. Fix any that are off in the preview tool.
- **Stock and prices change.** The part numbers were checked in December 2026. Re-check stock when ordering; J2's LCSC listing (C17393620) has shown low stock at times.
- **Opto (EL817S1(C)(TU)-F):** Everlight's datasheet gives the S and S1 lead forms the same recommended pad layout, which is what the 9.53 mm footprint is drawn for.
