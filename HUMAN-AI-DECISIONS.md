# Human / AI decision record

This board was designed by a person (the repository owner) working with an AI assistant (Anthropic's Claude) over several sessions. This page records which decisions came from whom, so a reviewer can tell a requirement the owner set from a detail the AI chose, and push hardest on the second kind.

![Who made each design decision, overall and by phase](docs/img/decisions-by-phase.svg)

![Decisions in order, coloured by who made them](docs/img/decisions-timeline.svg)

Of the 74 decisions whose origin is recorded, the human made 53 (72 %, including 13 chosen from options the AI laid out), 4 came from the AI and were explicitly accepted, and the AI made 17 (23 %) without explicit review. 4 early decisions are not attributable.

Reading the chart: **scope and publication were set by the human; the AI's share is concentrated in rev 2, where it did the layout.** In rev 3 VB the owner directed the layout line by line in review, so most rev 3 decisions are his. The orange segments are where independent review is most useful.

## Categories

| Code | Meaning |
|---|---|
| `H` | The human set it: a requirement, a choice, or a correction |
| `H<-AI` | The human chose, from options or facts the AI supplied |
| `AI->H` | The AI proposed it and the human explicitly agreed |
| `AI` | The AI decided while implementing, and the human did not explicitly review it |
| `?` | Made in an earlier session whose notes do not say who proposed it |

## Decisions

| # | Phase | Decision | Who | Note |
|---|---|---|---|---|
| 1 | Scope | Build an opto-isolated ATX power interface for ESP-KVM | `H` |  |
| 2 | Scope | Circuit: two PC817s, 390 ohm series resistors, 10 k boot guard, internal pull-up on the sense input, GPIO 21/22/20 | `H` | Carried over from the hand-wired harness the human built and measured first |
| 3 | Scope | Wiring rules (single KVM ground, collector to the high pin, sense anode to the rail, polarity in firmware) | `H` | From the harness; parts may have been worked out with an AI in earlier sessions |
| 4 | Scope | Priority order: functional, elegant circuit, I/O connectivity, form factor | `H` |  |
| 5 | Scope | Through-hole only; deliver KiCad project plus Gerbers | `H` |  |
| 6 | Rev 1 | PicoBlade connectors, 1x4 to the KVM and 1x6 to the motherboard | `?` | Made in an earlier session; the record does not say who proposed it |
| 7 | Rev 1 | No LEDs on the board | `?` | Earlier session |
| 8 | Rev 1 | Reset channel laid out but not fitted | `?` | Earlier session |
| 9 | Rev 1 | Board size 57 x 41 mm, four M3 holes | `?` | Earlier session |
| 10 | Rev 1 | 5 mm KVM-to-target clearance enforced as a KiCad design rule | `AI` |  |
| 11 | Rev 1 | Generate schematic and board from scripts, with a netlist check against the intended circuit | `AI` |  |
| 12 | Rev 1 | 5% carbon-film resistors are acceptable | `H<-AI` | Human found only 5% parts and asked; AI confirmed |
| 13 | Rev 2 | Add a USB pass-through: 4-pin header in, header for a USB-C breakout out, switch on the 5 V wire | `H` |  |
| 14 | Rev 2 | USB header pin order V D- D+ G | `H` | AI could not resolve it from the Waveshare schematic |
| 15 | Rev 2 | 5 V switch ships OFF | `H` |  |
| 16 | Rev 2 | Use a rated slide switch, no exposed jumper pins for power | `H` |  |
| 17 | Rev 2 | Reject a DIP switch | `H<-AI` | AI reported DIP poles are rated around 100 mA |
| 18 | Rev 2 | USB not isolated; USB ground kept off the opto-side ground net | `AI` |  |
| 19 | Rev 2 | Match the HDMI-to-CSI adapter outline and holes so the boards stack | `H` |  |
| 20 | Rev 2 | Right-angle connectors and switch | `H` |  |
| 21 | Rev 2 | Number J2 from the bottom pin to avoid crossing traces | `AI` |  |
| 22 | Rev 2 | Connector placement: J1 and J3 on the left edge, J2 and J4 on the right, switch on the top edge | `AI` |  |
| 23 | Rev 2 | Lane spacing, 45-degree routing, 0.4 mm tracks, 0.25 mm clearance, silk-to-edge check off | `AI` |  |
| 24 | Rev 2 | Put the breakout 10 mm in, lower J2, move the optos left | `H` | AI asked which reading was meant; human directed the layout |
| 25 | Rev 2 | Keep the sense channel between power and reset | `AI->H` | Human suggested moving it; AI argued for the middle; human later endorsed it as a good call |
| 26 | Rev 2 | Drop the top-right mounting hole for the 12 mm breakout | `H` |  |
| 27 | Rev 2 | Breakout lies flat on a straight header, its edge flush with the board edge | `H` |  |
| 28 | Rev 2 | Breakout pad position (x = 33.7 mm), estimated from a product photo | `AI` |  |
| 29 | Rev 2 | A 0.5 A switch is adequate | `H<-AI` | Human could only find 0.5 A parts; AI showed a USB 2.0 port supplies 0.5 A |
| 30 | Rev 2 | Use the SK12D07VG3 slide switch | `H` |  |
| 31 | Rev 2 | Custom switch footprint, including the estimated mounting-leg span | `AI` |  |
| 32 | Rev 2 | Mounting holes drawn as 2.7 mm (M2.5) | `AI` | Read from the adapter's outline drawing |
| 33 | Rev 2 | Call the result rev 2 | `H` |  |
| 34 | Publish | Publish free for anyone; audience is ESP-KVM and PiKVM users who want to use or critique it | `H` |  |
| 35 | Publish | Repository layout (rev1/, rev2/, docs/) and README structure, including an upfront status section | `AI` |  |
| 36 | Publish | Licence CERN-OHL-P v2 | `H<-AI` | AI offered three licences and recommended this one |
| 37 | Publish | Push to main; copyright IMUR | `H<-AI` | Picked from options |
| 38 | Publish | Lead with ESP-KVM; list the author's Waveshare and 52Pi hardware | `H` |  |
| 39 | Publish | P4-WIFI6-POE-ETH: leave the USB section empty, not a mismatch | `H` | Corrected AI, which had framed it as a limitation |
| 40 | Publish | Present the PCB as a populate-what-you-need platform, with worked builds | `H` |  |
| 41 | Publish | First-power-up procedure, design-notes text, PiKVM GPIO table, review-wanted list | `AI` | Human has not reviewed these line by line |
| 42 | Publish | Parts by MPN with distributor links and search terms; no Amazon; crimping and PicoBlade/JST references | `H<-AI` | AI suggested MPN-first; human set the shape |
| 43 | Publish | Use real diagrams (Mermaid or pre-rendered), not text art | `H` |  |
| 44 | Publish | Diagram content and drawing | `AI` |  |
| 45 | Publish | Flag the USB-C breakout's CC resistors for C-to-C cables | `AI` | Open question, see Review wanted |
| 46 | Publish | Keep this decision record | `H` |  |
| 47 | Publish | Redo the diagrams from scratch: show every channel, clearer layout | `H` | First version showed only two channels; Mermaid layout was messy |
| 48 | Publish | Diagram set (circuit, system, board maps, cable), drop Mermaid, generate board maps from the KiCad files | `AI` |  |
| 49 | Publish | Add charts to the decision record | `H` |  |
| 50 | Publish | Explain in the README why ESP-KVM's suggested PC817 module is not enough | `H` |  |
| 51 | Publish | Make the README readable at a glance | `H` |  |
| 52 | Publish | README structure: at-a-glance table, module comparison table, collapsed layout section | `AI` |  |
| 53 | Publish | Move the decision record to the repository root | `H` |  |
| 54 | Build | Rev 1 built (5 boards, PCBWay) and verified first time: power, sense and reset | `H` | Assembled the night the boards arrived |
| 55 | Build | Rev 2 built (20 boards) and verified: power, sense and reset | `H` |  |
| 56 | Build | Rev 2 mounting holes found mirrored left to right against the HDMI-to-CSI adapter | `H` | Found when stacking |
| 57 | Build | Rev 2 right-angle PicoBlade fitted reversed by copying rev 1's orientation | `H` | Builder note; check the latch side |
| 58 | Rev 3 | Split rev 3: VA through-hole kit without LEDs, VB SMD with LEDs assembled by the owner | `H` |  |
| 59 | Rev 3 | VB indicator LEDs on the V lane, target-on sense, and the power and reset presses | `H` |  |
| 60 | Rev 3 | Press LEDs show "command sent"; true press confirmation (a detect opto per channel) deferred | `H<-AI` | AI explained a GPIO-side LED cannot see a miswire |
| 61 | Rev 3 | VB V lane protection: polyfuse plus CH213K ideal diode against back-feed | `H<-AI` | Human asked which fault is most damaging; AI recommended |
| 62 | Rev 3 | USBLC6-2SC6 ESD clamp on D+ and D- | `AI` | Superseded: dropped in the all-SMD pass, no room beside the on-board USB-C |
| 63 | Rev 3 | D2 in series with the sense opto, with solder jumper JP1 to bypass it for 3.3 V sources | `AI` | Needs a bench test |
| 64 | Rev 3 | Even 5.7 mm opto pitch (RST- takes one 45-degree jog) | `AI->H` | Superseded: 5.82 mm in the later optimization pass |
| 65 | Rev 3 | Turn the layout 180 degrees inside the outline so the holes match the adapter | `H<-AI` | Human chose this over moving the holes. Superseded: the turn moved the holes with the circuit; see the 3.5 mm placement below |
| 66 | Rev 3 | Go full SMD on VB: SMD slide switch, on-board 16-pin USB-C, SMD PicoBlades | `H` | Layout done; not yet ordered |
| 67 | Rev 3 | Hole pattern 3.5 mm from the target-side edge relative to the circuit (the 180-degree turn had defeated the purpose) | `H` |  |
| 68 | Rev 3 | KVM and USB PicoBlades side by side, centred on the KVM edge | `H` |  |
| 69 | Rev 3 | 16-pin USB-C only; the 6-pin parts on hand are power-only | `AI->H` |  |
| 70 | Rev 3 | Voice layout review: one bend per lane, U-shaped power chain, ground vias in a column, straight USB data lines | `H` | Terms: kink = unneeded bend, bend = 45-degree turn, jog = sideways offset |
| 71 | Rev 3 | D- crossover stays a tee via below the line; a D+ loop behind the USB-C pads was tried and rejected | `H<-AI` | Human preferred the tee to the loop |
| 72 | Rev 3 | KVM resistors in one column numbered by channel (R1 R2 R4 power, R5 R6 R7 reset), LEDs in their own column | `H` | Brings back the third mounting hole; LED sense crosses on the back |
| 73 | Rev 3 | Optos re-spaced to 5.82 mm and packed between the USB data lines and the third hole so the column rows meet the opto pins | `H<-AI` | R5 and R7/D4 cannot land on opto pins; done by a Fable 5.2 pass |
| 74 | Rev 3 | JLCPCB and PCBWay assembly files generated from the board (pad-centre positions, KiCad rotations) | `AI->H` |  |
| 75 | Rev 3 | Dual-fit switch footprint: G-Switch MK-12C02-G015 (1 A, fab-placeable) or the owner-sourced switch; paste sized for a home stencil | `H<-AI` | The owner-sourced switch is likely rated about 50 mA |
| 76 | Rev 3 | Keep D2 in series with JP1 for now; a KVM-side D2 needs a 3.3 V wire J1 does not carry | `H` | Removing D2 discussed, not decided |
| 77 | Rev 3 | U6 becomes a TI LM66100 (SC-70-6) with a 1 uF input cap; the WCH CH213K was out of stock at JLCPCB and LCSC | `H<-AI` | Owner picked LM66100DCKR in JLCPCB's stock; AI redrew U6 and C1 |
| 78 | Rev 3 | Optos for JLCPCB assembly: GOODWORK PC817C (C3025164), SMD-4P gull-wing | `H` | EL817S1 was short at JLCPCB |

## Open, not yet decided

| Item | Status |
|---|---|
| Swap J2's LED pair order to remove the one 90-degree jog | AI proposed; human has not decided |
| Fit the reset channel by default | Human fits it in practice; rev 3 VB fits it by default |
| Target-side SMD buttons for power and reset, usable without the KVM | Human tabled for later |
| Through-hole pads in parallel with J2 so the case front-panel leads still work | Human raised; not decided |
| Check the real standoff clears R6 at the third hole (about 0.06 mm margin) | Open |
| D2 in series with the sense opto fails on 3.3 V PLED sources (needs JP1 bridged); remove D2 or keep | Human deferred |

## How this record was made

- Compiled by the AI at the owner's request, from the conversation that produced rev 2 and the publication, and from summary notes of earlier sessions. Rev 1 entries are the least certain; anything unclear is marked `?` rather than guessed.
- One row per decision that shaped the design or the docs. Mechanical steps (re-running DRC, re-exporting files) are not counted. The weighting is by count, not importance.
- The data lives in `docs/human-ai-decisions.csv`; this page and the charts are generated from it by `docs/img/make_diagrams.py`. Edit the CSV, then re-run the script.
- The owner can correct any row. If you contribute, add your decisions with your handle in the `who` column.
