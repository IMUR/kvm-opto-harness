# Rev 2 build log

| | |
|---|---|
| Fab | PCBWay, 20 boards, 2-layer 1.6 mm, about $77 delivered |
| Arrived | No defects |
| Fitted | U1-U3 PC817, R1-R5, right-angle PicoBlades, SW1, USB-C breakout on J4 |
| Result | Two boards assembled and tested: power press, power-LED sense and reset all work |

![rev 2 assembled](docs/photos/rev2-assembled.jpg)

![rev 2 bare boards](docs/photos/rev2-bare.jpg)

## Notes

- **Harder to solder than rev 1.** Tighter spacing on the 45 x 30 mm outline.
- **Mounting holes are mirrored.** For the intended stacking direction, the hole pattern is mirrored left to right against the HDMI-to-CSI adapter. Because the pattern is symmetric top to bottom, turning the board 180 degrees should line it up (not yet tried). Fixed in rev 3 by turning the layout 180 degrees inside the outline.
- **A PicoBlade went on reversed.** The right-angle headers were fitted in the same orientation as rev 1's vertical ones, which flipped one of them. Check the latch side against the silkscreen outline before soldering; this is a builder note rather than a board fault.
