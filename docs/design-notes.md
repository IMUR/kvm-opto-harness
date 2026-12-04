# Design notes

Reasons behind the choices, so they can be argued with.

## Circuit

- **PC817, DIP-4.** Cheap, everywhere, hand-solderable, and the same part most "2-channel opto module" breakouts use, so the board is a tidy version of a circuit people already build on perfboard.
- **390 ohm on the KVM side (R1, R4).** (3.3 V - about 1.2 V) / 390 = about 5.4 mA through the opto LED. With a PC817's minimum current transfer of 50 % that is at least 2.7 mA available at the transistor, against a front-panel switch input that typically asks for well under 1 mA.
- **390 ohm on the sense side (R3).** Same part value on purpose: one resistor value for the whole BOM. The motherboard adds its own series resistance, so the real current depends on the board.
- **10 k pull-down (R2, R5).** Holds the drive line low while the microcontroller's pin floats during boot or flashing, so the PC is not power-cycled by a reboot of the KVM.
- **No pull-up on the sense line.** The controller's internal pull-up is enough for an open collector a few centimetres away, and it keeps 3.3 V off the board entirely.
- **No LEDs.** Fewer parts, and nothing that draws from the motherboard's LED pin.
- **Populate what you need.** Each channel is its own opto and resistors with no shared parts, so any of them can be left off. Sense sits between power and reset in the pin order, which keeps power-only, power + sense and all-three each on adjacent pins for shorter headers.
- **Reset is optional.** Most people want power control; reset is three parts away if you want it.
- **Polarity lives in firmware.** The board has no jumpers. Which pin is which, and which level means "pressed", are settings.

## Isolation

- **Why optos at all.** The KVM and the target usually run from different supplies. A shared ground through the front-panel header invites ground loops and back-feeding through pins you did not plan for. With optos, only light crosses the ATX side of the board.
- The only parts that bridge the two sides are the optos. The gap between their pin rows is the barrier.
- A custom KiCad design rule (`atx-opto.kicad_dru`) requires 5 mm between any copper in the KVM net class and any in the TARGET class. An edit that closes the gap fails DRC. This is far more than a 5 V system needs electrically; it is there to make the separation obvious and hard to break by accident.
- KVM ground is a pour on the back copper under the KVM half only. The target half has no pour and no common return: PWR-, PLED- and RST- are three separate nets.
- This is functional isolation between two low-voltage machines. It is not a safety barrier and is not rated for mains.

## USB pass-through (rev 2)

- It exists so the stack has one cable path to the target, not to add any USB function. Data lines are straight copper.
- Only 5 V is switched. The Waveshare ESP32-P4 boards expose their main 5 V rail on the USB header, so an always-connected V wire would tie the target's USB supply to the KVM's own supply. Default OFF is the safe state.
- The switch is rated 0.5 A, which matches what a USB 2.0 port will supply. A USB 3 or charging port can supply more than the switch is rated to carry.
- USB ground is not joined to the opto-side ground on the board. They are the same node inside the KVM, so this is about keeping return currents out of the pour, not isolation.

## Layout

- All signal tracks are on the front, 0.4 mm (rev 2) or 0.5 mm (rev 1). Nothing needs impedance control at these lengths for low/full-speed HID; high-speed USB is the untested case.
- Rev 2 copies the 45 x 30 mm outline and 30 x 23 mm hole pattern of the Waveshare HDMI to CSI Adapter (TC358743, outline drawing HC100F) so the two stack on standoffs. The fourth hole is left out to make room for the USB-C breakout.
- Right-angle connectors on rev 2 keep the stack low; cables leave sideways.

## Generated, not drawn

The schematic and board are written by scripts in each revision's `tools/`. `netcheck.py` compares the schematic's netlist with a hand-written list of what should connect to what, and the board takes its nets from the schematic export, so the three cannot drift apart. The cost is that layout changes are code changes. Editing the `.kicad_pcb` by hand works too; you just lose the regeneration.
