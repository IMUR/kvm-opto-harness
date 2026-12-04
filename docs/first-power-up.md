# First power-up checks

Ten minutes with a multimeter, once per board and once per target PC. The order matters: each step only connects one new thing.

## 1. Bare board, nothing plugged in

- Continuity between J1 GND and **every** J2 pin: must be open.
- Continuity between any J1 pin and any J2 pin: must be open.
- Rev 2: SW1 slid to OFF. Check J3 pin 1 to J4 pin 1 is open, and closes when you slide it ON. Slide it back to OFF.
- Look at the optos: U2 sits turned 180 degrees from U1. That is intentional.

If anything on the KVM side conducts to anything on the target side, stop. Look for a solder bridge across the gap between the opto pin rows.

## 2. Find polarity on the target (PC in soft-off, harness not connected)

Soft-off means plugged in, PSU switched on, PC shut down (ACPI S5).

- **PWR_SW pair:** meter black lead on chassis ground, red on each pin. One reads about 3.3 V (some boards 5 V), the other about 0 V. The high pin is `+`.
- **RESET_SW pair:** same test, with the PC running if it reads nothing in soft-off.
- **PLED pair:** turn the PC on and measure across the pair. The positive pin is `+`. Write down the voltage. If it is under about 2 V with the case LED connected, see the note at the end.

## 3. Connect the target side only (KVM unplugged)

- Plug the cable into J2 and the motherboard header, case plugs into the second legs.
- The PC must not turn on by itself. The case button and LED must work as before.
- If the PC powers on or off when you plug in, a pair is on the wrong pins or shorted. Unplug and recheck step 2.

## 4. Connect the KVM side, ATX control disabled

- In the KVM firmware, set the pins and polarity (PWR: high = press. LED: low = on, internal pull-up). Leave ATX control **disabled**.
- Plug in J1. Nothing should happen to the target.
- Measure J1 PWR to J1 GND: about 0 V. If it sits high, the polarity setting is wrong, and enabling ATX would hold the power button down.

## 5. Enable and test

- Enable ATX control. The power-state reading should match the PC. Turn the PC off and on with the case button and watch it follow.
- Send a short press from the KVM with the PC off. It should start.
- A long press (4 s or more) forces power off, same as holding the real button.

## 6. USB (rev 2)

Leave SW1 OFF unless the target's USB port is the KVM's only power source. See [wiring.md](wiring.md#usb-pass-through-rev-2-only).

## If the LED reading is wrong

- Always "off": PLED pair reversed, or too little current. Unplug the case LED from its leg and try again. If that fixes it, the case LED is taking the current; a lower value for R3 (220 ohm) is the first thing to try (untested), and an issue report would be welcome.
- Always "on": the sense pin is not pulled up, or the motherboard keeps PLED powered in soft-off (some blink it in sleep).
