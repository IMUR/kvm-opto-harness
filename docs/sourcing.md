# Sourcing parts

Parts are listed by manufacturer part number (MPN) and plain spec, so you can buy them anywhere. Distributor links are examples that were checked when this page was written; stock and prices change. If a link is dead, paste the MPN into any distributor's search, or use the search terms given.

Quantities depend on which channels you fit: see [build-variants.md](build-variants.md). The full per-revision lists are in `rev1/docs/bom.csv` and `rev2/docs/bom.csv`.

## On the board

| Ref | Part | MPN / spec | Example source | Search terms |
|---|---|---|---|---|
| U1-U3 | Optocoupler, transistor output, DIP-4 | Sharp PC817X2NSZ9F (any PC817 in DIP-4 works; LiteOn LTV-817 is a common equivalent) | [Digi-Key](https://www.digikey.com/en/products/detail/sharp-socle-technology/PC817X2NSZ9F/7942022), [LCSC C390734](https://www.lcsc.com/product-detail/C390734.html) | `PC817 DIP-4`, `LTV-817` |
| R1, R3, R4 | 390 ohm, 1/8 W or 1/4 W, axial, 5% is fine | Any carbon or metal film | any | `390 ohm 1/4W axial resistor` |
| R2, R5 | 10 k, same style | Any | any | `10k 1/4W axial resistor` |
| J1 (rev 2), J3 | PicoBlade header, 1x4, right angle | Molex 53048-0410 | [Digi-Key](https://www.digikey.com/en/products/detail/molex/0530480410/242866) | `53048-0410`, `PicoBlade right angle 4 pin` |
| J2 (rev 2) | PicoBlade header, 1x6, right angle | Molex 53048-0610 | Digi-Key, Mouser | `53048-0610` |
| J1 (rev 1) | PicoBlade header, 1x4, vertical | Molex 53047-0410 | Digi-Key, Mouser | `53047-0410` |
| J2 (rev 1) | PicoBlade header, 1x6, vertical | Molex 53047-0610 | [Farnell](https://it.farnell.com/en-IT/molex/53047-0610/conn-hdr-6pos-1row-1-25mm/dp/9733078) | `53047-0610` |
| Shorter headers | For partial builds | 53048-0210 / -0310 (right angle), 53047-0210 / -0310 (vertical) | Digi-Key, Mouser | as MPN |
| J4 (rev 2) | Pin header, 1x4, 2.54 mm, straight | Any breakaway male header | any | `2.54mm male pin header breakaway` |
| SW1 (rev 2) | Slide switch, SPDT, right angle, 2.0 mm pitch, 0.5 A 50 V DC | SK12D07VG3 (generic, made by several companies) | [LCSC C431547](https://www.lcsc.com/product-detail/C431547.html) | `SK12D07VG3`, `SK12D07 right angle slide switch` |
| USB-C breakout (rev 2) | Small USB-C receptacle board with 4 pads V D- D+ G at 2.54 mm, about 12 x 15 mm | Generic, no MPN | any | `USB-C female breakout 4 pin` |

Notes:

- **SW1 footprint.** The board's footprint was drawn from the SK12D07VG3 listing and a partly legible drawing. Check the two mounting legs against your part before soldering. See [rev2/README.md](../rev2/README.md#open-items).
- **USB-C breakout and CC resistors.** If the target end of your USB cable is USB-C (a C-to-C cable from a USB-C port), the breakout needs 5.1 kΩ resistors from each CC pin to ground, or the target will not see a device or supply 5 V. Many of these breakouts have them; look for two tiny resistors near the connector. With a USB-A port and an A-to-C cable they are not needed.
- **PC817 suffix letters** set the current transfer ratio bin. Any bin works here; the design assumes the worst-case minimum (50 %).

## Cables (PicoBlade)

The KVM and target leads need PicoBlade plugs: a crimp housing plus crimp terminals.

| Part | MPN | Notes |
|---|---|---|
| Housing, 2 to 6 positions | Molex 51021-0200 ... 51021-0600 | The last digits before `00` are the position count |
| Crimp terminal, 26-28 AWG | Molex 50079-8100 (loose) or 50079-8000 (reel) | Female terminal for 51021 housings |
| Pre-crimped leads | Molex sells PicoBlade wires with terminals already crimped on; generic ones are common | Saves buying a crimp tool |

Search terms for the easy route: `PicoBlade pre-crimped wire`, `Molex 51021 pre-wired kit`, `MX1.25 pre-crimped cable`. Kits with loose housings and wires that already have terminals crimped on are widely sold. They are usually clones, not Molex, which is fine for this use; check the pitch is 1.25 mm.

For the motherboard end you also need 2.54 mm two-pin female housings (often called "Dupont"), to land on the front-panel header and to take the case's own plugs. Search: `2.54mm Dupont 2 pin housing`, `Dupont pre-crimped jumper wire`.

## Naming confusion: PicoBlade, "MX1.25", "JST 1.25"

- **PicoBlade** is a Molex product family with 1.25 mm pitch. That is what this board's footprints are.
- **"MX1.25"** is the generic name sellers (and Waveshare) use for PicoBlade-compatible parts.
- **"JST 1.25" or "Micro JST 1.25"** is a seller name that is often attached to the same PicoBlade-style clones. JST is a company, not a connector type, and JST's own 1.25 mm family (GH) is a different, non-mating connector. Go by the shape and the PicoBlade or 51021 / 53047 / 53048 numbers, not by the word "JST".

Further reading:

- [JST is not a connector](https://hackaday.com/2017/12/27/jst-is-not-a-connector/) (Hackaday): why "JST connector" does not identify a part.
- [Common JST connector types](https://www.mattmillman.com/info/crimpconnectors/common-jst-connector-types/) (Matt Millman): how to tell the families apart by pitch and shape.

## Crimping

PicoBlade terminals are tiny and hard to crimp well with generic tools. Options, easiest first:

1. **Buy pre-crimped leads** (above) and just push them into housings.
2. **Engineer PAD-11** hand tool, which Matt Millman reports does well on PicoBlade. Cheaper copies exist but are rated worse.
3. The official Molex tool, if you already have access to one.

Do not solder crimp terminals instead: solder wicks up the strands and the wire breaks at the stiff point.

Further reading:

- [Wire-to-board connectors and crimp tools](https://www.mattmillman.com/info/crimpconnectors/) (Matt Millman): the reference guide; has a PicoBlade section and explains why not to solder terminals.
- [Inside the secret world of crimping](https://hackaday.com/2019/02/28/inside-the-secret-world-of-crimping) (Hackaday): short introduction to the same guide.
