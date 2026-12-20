# MAIN L board: outline, stack-up and placement study

Status: phase 1 only. The board has an outline, a stack-up, rules, all 244 MAIN L footprints imported
and a placement study. Nothing is routed.

The PCB file also holds the 64 footprints of the right-cup board (SUB R, references 8xx, touch controller included). That board has a provisional outline, drawn to the right of MAIN L (see [SUB R outline](#sub-r-outline) below), but no placement: `place.py` sets its footprints down in a grid below MAIN L. Its nets are separate from MAIN L's (GND_R, VSYS_R), so no ratsnest line joins the two boards.

**Do not order this board.** The outline, the hole positions and the connector positions are
estimates read from two teardown photos, good to about 1.1 mm. They must be replaced by caliper
measurements of a real WH-1000XM4 left main board first.

## How to regenerate

All board content is produced by scripts under `scripts/layout/`. Coordinates in the scripts are
board millimetres from the top-left corner of the outline, top view, X right, Y down.

| Step | Command | Result |
|---|---|---|
| 1 | `python scripts/layout/outline_from_photo.py <top photo> <bottom photo>` | `main-l-outline.json`, two overlay images |
| 2 | KiCad python: `scripts/layout/board_setup.py` | layers, stack-up, rules, net classes, Edge.Cuts, holes |
| 3 | KiCad python: `scripts/layout/import_netlist.py` (`--check` changes nothing) | footprints and nets, same result as "Update PCB from schematic" |
| 4 | KiCad python: `scripts/layout/place.py` | placement, `main-l-placement.csv` |
| 5 | `bash scripts/layout/render.sh` | 2D and 3D pictures, `main-l-drc.json` |
| 6 | KiCad python: `scripts/layout/report.py` | `main-l-placement-report.txt` |

"KiCad python" is `C:\Program Files\KiCad\10.0\bin\python.exe`. Step 1 needs Pillow. The two
photos are images 13 and 15 of the 52Audio teardown; they are not stored in the repository. The
two overlay images in this folder are derived from those photos, so check the credit and licence
before publishing them.

## Outline

Method: the scale of each photo comes from parts of known size visible in it.

| Reference | Scale |
|---|---|
| Top photo: key FPC pitch, microphone FPC pitch, relay header pitch, RF receptacle, tantalum capacitors | 17.1 to 18.3 px/mm, used 17.4 |
| Bottom photo: proximity FFC pitch | 17.8 px/mm |

The scale is trusted to 2.5 %. The board edge was traced on the top photo and checked against
the mirrored bottom photo; the largest disagreement between the two is 0.33 mm.

| Item | Value |
|---|---|
| Size | 31.9 x 36.6 mm, each within 1.1 mm |
| Corners | top corners rounded about 1.2 mm, bottom-left chamfer 2.9 x 3.45 mm, bottom edge 0.5 mm higher at both ends |
| H1 | (27.70, 2.25), 2.1 mm |
| H2 | (2.35, 2.25), oval 2.1 x 2.6 mm at 45 degrees |
| H3 | (2.30, 21.65), 2.0 mm |
| H4 | (29.85, 31.05), 1.7 mm |
| H5 | (29.75, 34.40), 2.2 mm, has a gold ring on the original |
| Wire pad row | 10 pads, pitch 2.14 mm, y = 34.45, x = 7.2 to 26.45 |
| Two more wire pads | (25.15, 30.5) and (27.3, 30.5) |

Not reproduced: the break-off stub on the right edge (y 20.7 to 23.5) and the small relief
notches. The holes are drawn as cut-outs, not as plated pads. Lens distortion and perspective
were not corrected; both photos are close to square-on.

## SUB R outline

A first outline for the right-cup board is on Edge.Cuts, 60 mm to the right of MAIN L. It is weaker than the MAIN L outline in two ways:

- **It is traced from an XM3 board**, not an XM4: one spare-part listing photo ("For Sony WH1000XM3 Right Ear PCB"). The XM4 board is believed to be close. That is not checked.
- **The scale is a guess.** No connector pitch can be read in the photo, so the scale comes from assumed part sizes (an 8 mm sticker, 0805 capacitors, a 2520 inductor, a 2.2 mm screw hole). They agree within 10 %, which is 6 mm over the length of the board.

| Item | Value |
|---|---|
| Size | 63.05 x 36.75 mm, each within 6.6 mm. Area 687 mm2 |
| Shape | crescent, 11 to 13 mm wide; outer edge two arcs (r 27.4 and 45.2 mm), inner edge one arc (r 29.7 mm), V notch before the right arm |
| H1 | (4.05, 4.95), 4.4 mm |
| H2 | (6.40, 21.75), 2.2 mm |
| H3 | (33.05, 32.20), 3.5 mm, has a plated ring on the original |

The shape itself follows the photo within about 0.3 mm at the adopted scale. Not reproduced: a notch with a gold tab on the outer edge and a gold part in the step of the right arm.

To change it: edit `S`, `VERTS` or `HOLES_PX` in `scripts/layout/sub_r_outline_from_photo.py`, run it (it writes `sub-r-outline.json`), then run `scripts/layout/board_setup.py --drawings-only` with KiCad's Python. The photo is not stored in the repository.

## Stack-up and rules

Six layers, 0.8 mm, through vias only, ENIG.

Why six layers: the ADAU1787 is a 42-ball package at 0.35 mm pitch and the board is small and
full on both sides. Four layers leave no solid ground plane once the codec, the SDIO bus and the
power rails are routed.

Why 0.8 mm: the original board is thin (thickness not measured, to be confirmed) and the cavity
height is unknown. 0.8 mm is also the thinnest option where JLCPCB's normal via sizes apply, and thin
dielectrics keep the ground plane close to the outer layers. 1.0 mm would be stiffer but takes
0.2 mm from an unknown cavity height.

| Layer | Use |
|---|---|
| F.Cu | parts, short signal and codec fan-out |
| In1 | ground plane, unbroken |
| In2 | signals, mainly digital |
| In3 | signals and analog, kept apart from the switcher area |
| In4 | power planes: VSYS, 3V3, 1V8 |
| B.Cu | parts, short signal |

Rules written to the project and to `OpenHeadphone.kicad_dru` (JLCPCB multilayer capabilities,
read from their site in December 2026):

| Rule | Value |
|---|---|
| Default track and gap | 0.127 mm / 0.127 mm |
| Default via | 0.45 mm pad, 0.2 mm hole |
| Inside the codec courtyard only | 0.09 mm track and gap, via 0.25 mm pad, 0.15 mm hole |
| Via in pad | allowed, filled and capped |
| Hole to hole | 0.2 mm vias, 0.45 mm pads |
| Copper to board edge | 0.3 mm |
| Blind, buried and micro vias | forbidden |

Net classes: Default, USB, Power (0.3 mm), Switcher (0.5 mm), Analog (0.15 mm).

Placeholders: the dielectric thicknesses in the stack-up table are nominal values, not JLCPCB's
actual 0.8 mm six-layer build, so the USB pair geometry is not calculated yet. JLCPCB advertises
filled vias and ENIG at no extra cost on six layers; confirm at quote time.

## Placement

Fixed by hand (table `FIXED` in `place.py`):

- ESP32-S31 module on top, antenna flush with the right edge, where the original antenna is. The
  module footprint carries Espressif's keep-out; everything right of x = 25.9 mm is kept free of
  parts on both sides.
- Connectors J1 (relay header), J2, J3 and J4 at the positions of the original connectors.
- Wire pads SP1 to SP12 at the positions of the original pads. Which wire goes to which pad is an
  assumption.
- Buck-boost converter and inductor on the bottom, top-left, next to the battery input and as far
  from the codec as the board allows.
- ADAU1787 on top near the bottom edge, analog side toward the wire pads, 1.8 V regulator
  directly underneath, decoupling tied to its balls.
- ES7243E on the bottom next to the jack pads.
- Level shifters on the bottom between module and codec.
- microSD socket on the bottom under the module, card leaving over the top edge.

Everything else is placed automatically, nearest free spot to the pins it connects to, with
courtyards never overlapping. This is a feasibility study. It shows what fits; it is not a
finished placement and several groups need hand tuning (for example the buck-boost feedback
divider ended up 8.6 mm from the converter).

### What fits

| | Top | Bottom |
|---|---|---|
| Parts placed | 78 | 109 |
| Courtyard area used | 924 of 1100 mm2, 84 % | 718 of 880 mm2, 82 % |

Both sides are full: the placer finds no free spot for another 0402 part. One side only is not
possible: the parts now on the board need 1642 mm2 and the top offers 1100 mm2.

### What does not fit

**Update 2026-12-20:** this section describes the first study, with every test pad and option on the board. Production now leaves 57 debug-only symbols off the board (36 test pads, the 20 not-fitted options, the BOOT switch; they live on the `devboard` branch), and all 187 remaining MAIN L parts have a place. The outline was then lengthened by 4 mm at the bottom edge (31.9 × 40.6 mm, provisional): top 76 % full, bottom 72 %. See D8b in [decisions.md](../decisions.md). The numbers below are kept as the record of why.

57 footprints, 255 mm2 of courtyard, have no place:

| Group | Count | Area | Parts |
|---|---|---|---|
| Fitted parts | 2 | 45 mm2 | SW301 (BOOT switch), C401 (SD supply capacitor) |
| Not-fitted options | 20 | 57 mm2 | C203 C209 C305 C306 C507 C508 R205 R206 R303 R305 R311 R317 R505 R512 R615 R616 R619 R620 U201 Y501 |
| Test pads | 35 | 153 mm2 | all except EN, BOOT, UART TX/RX, GND and 3V3 |

Options, least bad first:

1. **Remove the microSD socket and its level shifters from this board** (16 parts, about
   280 mm2). Then only 3 footprints are left over (C507, SW301, TP318). Cost: no SD card, or the
   socket moves to another board or a flex.
2. **Drop the BOOT switch, the spare-GPIO test pads TP308 to TP324 and the optional crystal
   Y501.** Not enough alone: 38 footprints are still left over. Cost: less debug access; BOOT is
   still reachable on its pad.
3. **Smaller test pads** (0.6 mm instead of 1.0 mm) or pads only on nets needed for bring-up.
4. **0201 passives** for decoupling and pull-ups. Frees area (amount not calculated),
   costs hand-rework ability. This changes the BOM, so it was not done here.
5. **Smaller FPC connectors.** The JUSHUO AFC01 parts are larger than the originals (10-pin body
   9.4 mm against about 6.5 to 7 mm).
6. Allow test pads in the corners of the antenna keep-out. Not recommended.

### Known compromises in the current placement

| Item | State |
|---|---|
| J3 | corner is about 0.1 mm outside the chamfer; 0.35 mm from the module |
| J2 | mouth 0.1 mm from the top edge; pads 0.35 mm from the module |
| J4 | about 2.2 mm further into the board than the original; FFC reach not checked |
| SP8, SP9, SP10 | wire pads inside the module's keep-out, as on the original board |
| SD card | sliding out over the top edge is a guess; the cavity there is unknown |
| USB series resistors | 10.7 mm from the module pads, which are under the module |
| Height | module 3.1 mm on top against about 1.9 mm on the original; bottom about 2.0 mm, same as original |

### Checks

- Schematic parity: 0 issues. `import_netlist.py --check` (both boards): 290 symbols, 289 footprints (the cable W1 has none), 220 nets. MAIN L alone was 244 symbols, 244 footprints, 185
  nets, 663 pins, 0 changes.
- DRC: no copper or clearance errors. 12 courtyard overlaps: 5 on the board, all against the
  module's oversized courtyard (J2, J3, SP8, SP9, SP10); 7 among the parked parts beside the
  board. 487 unconnected items, as expected. Silkscreen warnings were not cleaned.
- Critical net lengths are in `main-l-placement-report.txt`. Good: switch nodes 1.8 mm, codec
  inputs 2.4 to 3.3 mm, I2S 1.6 to 6.1 mm. Long: SDIO data 14 to 21 mm, right-channel audio to J1
  15 to 17 mm (unavoidable, J1 and the codec are at opposite corners).

## To measure on a real unit

1. Board outline, thickness, and all five hole positions and diameters.
2. Position, pitch, pin count and contact side of each connector, and FFC lengths.
3. Which wire goes to which pad, and the pinout of every flex.
4. Free height above and below the board, in particular where the module (3.1 mm) would sit.
5. Whether a microSD card can leave over the top edge.
6. Original antenna position and the plastic or metal around it.

## Routing

Not worth routing for manufacture now: the outline is uncertain by more than a connector pitch,
the pinouts are assumed, and the full BOM does not fit. Useful demonstrations that survive a
later outline change: the ADAU1787 fan-out, the buck-boost loop, and the module with USB.
