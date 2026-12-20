# Teardown: Sony WH-1000XM4

**Status: desk research done from published sources (December 2026). Physical teardown not started.** This is step 1 of the [roadmap](../../README.md#roadmap): it tells us whether the core board fits.

Nothing below was measured on a real unit. Cells marked *(published, unverified)* come from a source's text or photos. Cells marked *(photo estimate)* are pixel measurements on published photos, scaled from known parts, good to about ±1.5 mm. Cells marked *(inferred)* are deductions. Check each one on the real unit.

Sources:

- **SM**: Sony service manual Ver. 1.1, 9-896-654-02 ([ManualsLib](https://manualslib.com/manual/3242310/Sony-Wh-1000xm4.html), [Scribd](https://www.scribd.com/document/657493665/WH-1000XM4-Service-Manual)). Disassembly and exploded views only. It has no schematic, no block diagram and no pinout.
- **52A**: [52Audio teardown](https://www.52audio.com/archives/54160.html) (Chinese): IC list, battery, boards.
- **WB**: [Walkman Blog XM4 vs XM3](https://thewalkmanblog.com/2020/08/23/sony-wh-1000xm4-teardown-by-52audio/) (pages 1 to 3): flat photos of both sides of the main board.
- **iFixit**: [motherboard](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Motherboard+Replacement/167572), [battery](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Battery+Replacement/143625), [touch sensor](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Touch+Sensor+Replacement/167571), [mic array](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Microphone+Array+Replacement/167573).
- Not useful: the [FCC filing](https://fccid.io/AK8WH1000XM4) keeps its schematics confidential, and [open-anc-headphones](https://github.com/ElryanTheExplorer/open-anc-headphones) has no XM4 pinouts or measurements.

What the published sources say, in short:

- The main board (**MAIN L**) is in the **left** cup. The battery, charger, USB-C port and touch controller are in the **right** cup, on and around a second board (**SUB R**). One 14-wire cable through the headband links the two (SM, photos).
- 7 mics: 4 analog electret capsules for ANC (feedforward + feedback per side) and 3 MEMS mics on a flex for calls, which Sony calls the "DMIC module" (SM, 52A).
- Original chips: Sony QN1 (CXD90050), MediaTek MT2811 Bluetooth SoC, Cirrus CS48L32, Lattice iCE40UL1K on MAIN L. MPS MP2625B charger, TI BQ27421 gauge, Atmel ATSAMD21J17D touch MCU on SUB R (52A). All go away or need a decision.
- Stock behaviour: the headphone can't be used while charging ([Sony help guide](https://helpguide.sony.net/mdr/wh1000xm4/v1/en/contents/TP0002752841.html)).

| | |
|---|---|
| Donor model / variant | WH-1000XM4 (colour, serial, firmware version) |
| Date, who | |
| Used price paid | |
| Spare parts available (pads, headband, battery) | |
| Opening method (clips, screws, glue) | Ear pad unclips. Then four Phillips #00 screws per cup (silver, about 8 mm) release the outer cover. No glue on the covers. Battery and touch board are glued ([iFixit](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Battery+Replacement/143625), SM p28/p37) *(published, unverified)* |

Photos go in `docs/teardown/sony-wh-1000xm4/`. Keep each image under about 1 MB.

## 1. Boards and connectors

No connector carries a readable part number in any published photo. Pin counts and pitches are counted on photos unless the manual states them. No pinout is published for any of them.

| Board | Location (L/R cup) | Size (mm) | Connectors (type, pitch, pins, part number if marked) | Mating part found? |
|---|---|---|---|---|
| Main (MAIN L) | Left, on the back of the driver housing. 2 screws + 2 bosses (SM p42) | About 32.3 x 36.6, chamfered corners *(photo estimate from [WB](https://thewalkmanblog.com/2020/08/23/sony-wh-1000xm4-teardown-by-52audio/2/))* | See the MAIN L table below | Partly, see below |
| Sub (SUB R) | Right, beside the battery | C-shaped, roughly 45-50 long, 10-16 wide *(rough photo estimate)* | See the SUB R table below | No |
| USB-C (USB R) | Right, bottom of cup, 1 screw | Curved strip, about 29 x 6-9 *(photo estimate, scaled from the USB-C shell)* | USB-C receptacle (16-contact type). One 14-core FFC, about 0.5 mm pitch, to SUB R (SM p34, link target inferred) | unknown |
| Touch (TPAD R) | Right, glued inside the outer cover | Round, not measured | One 22-core FFC, about 0.5 mm pitch, to SUB R (SM p29) *(published, unverified)* | unknown |
| Buttons (KEY board) | Left, on the cup wall | unknown | Flex tail ("KEY L FPC") to MAIN L (SM p42) | see MAIN L |
| Jack (JACK L) | Left, bottom of cup, 1 screw ([52A](https://www.52audio.com/archives/54160.html)) | unknown | 4 enamelled wires soldered to MAIN L (SM p41) | n/a (solder) |
| Proximity (SENS L) | Left, behind the window in the driver baffle | About 9 x 6 *(rough)* | 6-core FFC to MAIN L (SM p42) | see MAIN L |
| NFC (NFC L) | Left, glued inside the outer cover | About 25 x 7 *(rough)* | 2 enamelled wires soldered to MAIN L (SM p39) | n/a (solder) |
| Thermistor (THM R) | Right, on the battery | small flex | 4-contact flex tail into SUB R (SM p30, [iFixit](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Battery+Replacement/143625) photo) | unknown |

### MAIN L connectors

| Goes to | Type | Pins | Pitch | Mating part found? | Source |
|---|---|---|---|---|---|
| Relay cable to SUB R (through the headband) | White wire-to-board header, side entry, thin discrete wires. Blue wire at the "B" mark end | 14 *(photo count)* | about 0.8 mm *(photo estimate)* | Geometry matches JST SUR (`SM14B-SURS-TF`), brand not confirmed. No LCSC listing found, Farnell stocks it | SM p41/p43, WB and iFixit photos |
| KEY L FPC (power + CUSTOM buttons, LEDs) | FPC connector, flex pulls straight out | 10 *(photo count, could be 9)* | about 0.5 mm | Generic 10-pin 0.5 mm FPC connector, e.g. LCSC C262659. Fit with Sony's flex not checked | SM p42, WB photo |
| DMIC module (3 call mics) | FPC connector, same family | 10 *(photo count)* | about 0.5 mm | as above | SM p37/p38, WB photo |
| SENS L (IR proximity), bottom side of the board | FFC connector at 45 degrees | 6 (SM: "6 core") | about 0.5 mm | Generic 6-pin 0.5 mm, e.g. LCSC C262655. Fit not checked | SM p42, WB photo |
| Left driver ("MDD L wire") | 2 soldered enamelled wires, green + natural | 2 pads | - | n/a | SM p41 |
| Jack board ("Jack wire") | 4 soldered enamelled wires | 4 pads | - | n/a | SM p41 |
| FF mic L | Shielded cable, black jacket, 2 solder joints | 2 pads | - | n/a | SM p40 |
| FB mic L | Shielded cable, white jacket, 2 solder joints | 2 pads | - | n/a | SM p40 |
| NFC L | 2 soldered enamelled wires | 2 pads | - | n/a | SM p39 |
| RF test port | Micro coax receptacle, about 2 mm. The antenna itself is a chip antenna on the board | 1 | - | not needed | WB photo *(inferred)* |

The 12 solder pads sit in a row of 10 along one edge plus 2 just above it. Which pad is which is not documented.

### SUB R connectors

| Goes to | Type | Pins | Pitch | Source |
|---|---|---|---|---|
| Relay cable to MAIN L | Same white wire-to-board family | 14 *(inferred from the other end)* | about 0.8 mm | SM p32 |
| Battery | White wire-to-board plug, red + black wires | 2 wires, housing may be 2- or 3-position | unknown | SM p28, iFixit |
| Touch panel | FFC connector, vertical entry | 22 (SM: "22 core") | about 0.5 mm | SM p29 |
| USB board | FFC connector | 14 (SM: "14 core") | about 0.5 mm | SM p34 |
| Battery thermistor flex | Small vertical FPC socket | 4 contacts | about 0.5 mm | SM p30, iFixit photo |
| Right driver | 2 soldered wires, red + natural | 2 pads | - | SM p33 |
| FF mic R / FB mic R | Shielded cables (black / white), 2 joints each | 4 pads | - | SM p33 |

### Relay cable (cross-headband)

14 thin wires in a black sleeve *(photo count)*. What each wire carries is not published. By deduction it has to carry battery power and ground, the right driver, the right FF and FB mic signals (analog), a control bus for the touch MCU, charger and gauge, and probably USB D+/D- *(inferred)*.

## 2. Mics

| Mic | Position | Analog or PDM? | Part marking | Wire / flex |
|---|---|---|---|---|
| ANC feedforward L | Top of left cup, in a rubber holder, facing out | Analog electret capsule (SM p22, [52A](https://www.52audio.com/archives/54160.html)) *(published, unverified)* | K563J272 seen on one ANC mic (52A) | Shielded cable, black jacket, soldered to MAIN L (SM p40) |
| ANC feedforward R | Top of right cup, same | Analog electret capsule *(published, unverified)* | unknown | Shielded cable, black jacket, soldered to SUB R (SM p33) |
| ANC feedback L | In front of the left driver, under a clipped cover | Analog electret capsule *(published, unverified)* | unknown | Shielded cable, white jacket, soldered to MAIN L (SM p40) |
| ANC feedback R | In front of the right driver, same | Analog electret capsule *(published, unverified)* | unknown | Shielded cable, white jacket, soldered to SUB R (SM p33) |
| Voice | 3 MEMS mics on a flex around the rim of the left outer cover (SM p38, WB photo) | Digital, PDM *(inferred from Sony's name "DMIC module" and the CS48L32 next to it)* | not readable | One 10-pin flex tail into MAIN L |

The four ANC mics need analog inputs with electret bias. Bias voltage is unknown.

## 3. Drivers

| | Left | Right |
|---|---|---|
| Diameter (mm) | 40, Sony part "Driver (040F062)" (SM p22, 52A) *(published, unverified)* | 40 *(published, unverified)* |
| DC resistance (Ω) | unknown. Impedance wired and powered off is 16 Ω at 1 kHz (SM p2), so about 16 Ω nominal *(inferred)* | same |
| Sensitivity (if measurable) | 101 dB/mW wired, powered off. 105 dB/mW powered on (SM p2) *(published, unverified)* | same |

## 4. Cavity and free space

- Room for the main board (L × W × max height, mm): the stock MAIN L is about 32.3 x 36.6 *(photo estimate)*. Height above and below it: unknown. Stock board has an antenna keep-out of about 7 x 9 on one edge, connectors on three edges and 4-5 holes.
- Room for a microSD socket (reachable from outside? behind the pad?): unknown.
- 3D scan or caliper sketch: (link)

## 5. Power

- Battery: Sony LIS1662HNPC (Murata cell), 3.7 V, 1100 mAh / 4.1 Wh, 6.3 x 40 x 38 mm, in the right cup. Protection board with PTC and protection IC on the cell ([52A](https://www.52audio.com/archives/54160.html)) *(published, unverified)*. Two wires (red, black) to SUB R. Connector type and pitch: unknown. The thermistor is separate, on its own flex to SUB R (SM p30).
- Charger and gauge: MPS MP2625B and TI BQ27421, both on SUB R, not on the main board (52A) *(published, unverified)*.
- USB-C board: 16-contact receptacle, so D+/D- pins exist. A Rohm BD11600 USB 2.0 data switch and an OVP IC are fitted (52A) *(published, unverified)*. Are D+/D− wired to the main board? Probably, since Sony's service tool writes data to MAIN L from a PC (SM p6) *(inferred)*, but the path is a 14-core FFC, then SUB R, then two of the 14 relay wires. CC resistors: unknown.

## 6. Controls

- Touch electrode layout / buttons: TPAD R is a round PCB with a grid of electrodes and one 22-core FFC. The controller is an Atmel ATSAMD21J17D on SUB R, not on the panel (52A, WB photo) *(published, unverified)*. Row/column split: unknown. Two SMD buttons (power, CUSTOM) on the KEY board in the left cup.
- Wear sensor (proximity), LEDs: one IR proximity sensor on the SENS L board in the left cup, 6-core FFC to MAIN L (SM p42). Part number unknown. Accelerometer: not identified in any source. Blue status LED on the left (KEY board), red charge LED on the USB board (SM p5, 52A). NFC tag board in the left cover, 2 wires to MAIN L. Barometer on MAIN L.

## 7. Aux jack

- TRS or TRRS? Switch contacts (jack-detect)? Not stated anywhere. The jack is on its own board in the left cup with 4 wires to MAIN L (SM p41). Likely L, R, GND and a detect switch *(inferred)*.

## 8. Verdict

Not possible from desk research alone. Points to settle on a real unit:

- The USB-C port and the main board are in different cups. High-Speed USB over the stock headband cable is doubtful. Either the SoC moves to the right cup (new SUB R), or USB speed is limited, or the headband cable is replaced.
- MAIN L is only about 32 x 37 mm. An ESP32-S31 module plus codec may not fit on that outline.
- Charger, gauge, battery connector and touch MCU sit on SUB R. "Works while charging" and touch both depend on what happens to that board.
- Every pinout (relay cable, button flex, DMIC flex, proximity FFC, touch FFC, USB FFC) has to be buzzed out. None is published.
- Still unknown: connector part numbers, battery connector, jack type, cavity heights, mic bias, driver DC resistance.
- Fits the core board? What has to change?
