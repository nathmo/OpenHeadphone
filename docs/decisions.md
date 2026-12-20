# Design decisions, rev A

Every trade-off made while turning the [README brief](../README.md) into a schematic, written so you can overrule any of them. Each entry says what was chosen, what it buys, what it costs, and what the alternative is.

Nothing here has been built or measured. Donor facts come from published teardowns and photos ([teardown worksheet](teardown/sony-wh-1000xm4.md)), not from a real unit. Anything marked **assumed** must be checked with a multimeter on a real XM4 before boards are ordered.

> [!WARNING]
> **Before any board is ordered: open a real WH-1000XM4 and check everything in [D9](#d9-what-is-assumed-about-the-donor).** All donor pinouts, pad positions and the outline are assumptions from photos. The same warning is on sheet 1 of the schematic and at the top of the README.

## Reviewed on 2026-12-20

| # | Your answer | What changed |
|---|---|---|
| D1 | Two boards are fine. Draw both in one project, with the cable as a symbol | One KiCad project, sheet 1 shows both boards and the cable (see D1) |
| D2 | Full-Speed USB is plenty | Nothing. Closed |
| D3 | Aux only when powered is acceptable | Nothing. Closed (the "why not bypass all the time" question is answered in D3) |
| D7 | Drop touch, then: keep the buttons as the fallback and try touch over I2C, with the Azoteq IQS550 | The right-cup microcontroller is gone. An IQS550 touch controller is drawn on a new sheet 9 (see D7) |
| D4 | Keep the ADAU1787 | Nothing. What JLCPCB stocks instead is listed in D4 |
| D8b | The board can be bigger | MAIN L is drawn 4 mm longer |
| D9 | Add a big warning | Warning on sheet 1, at the top of the README and of this file |

**The schematic is edited by hand from here.** It was first drawn by a Python generator. The generator is removed so that it cannot overwrite manual work; it is still in the history at commit `817c15a` (`scripts/schematic/`, `scripts/schgen/`). The KiCad files are now the source of truth. They have only been checked with `kicad-cli` (ERC, netlist, PDF), never opened in the KiCad window: do that first, and tell me if anything looks off. The layout scripts in `scripts/layout/` read the schematic through its netlist, so they keep working after manual edits.

## Still open: what I would look at first

| # | Decision | Why you should care |
|---|---|---|
| D4 | ADAU1787 codec (kept) | Best documented, one chip for both ears. Not stocked at LCSC, needs a 6-layer board with via-in-pad, and needs one binary blob exported from ADI's closed tool |
| D7 | Touch controller IQS550, buttons as fallback | The chip ships blank, JLCPCB had none in stock, and nobody knows yet whether Sony's panel is a grid it can read |
| D8b | The left board is 4 mm longer than Sony's | Everything has a place, microSD included, at 76 % / 72 % full. The extra 4 mm is a guess from photos and must be checked in a real cup |
| D9 | Every donor pinout is a guess | The schematic is complete, but the pin order on five connectors and eighteen solder pads is unverified |

## D1. Two boards: MAIN L (left cup) and SUB R (right cup)

**Finding.** The brief assumed one main board next to the battery and USB-C port. The service manual and teardown photos show otherwise:

- Left cup: the main board ("MAIN L", about 32 × 37 mm) with Sony's Bluetooth SoC and ANC chip, plus the buttons, aux jack, proximity sensor, three call mics and NFC.
- Right cup: a crescent-shaped board ("SUB R") with the charger, fuel gauge and touch controller, next to the battery, the USB-C daughterboard and the touch panel.
- One 14-wire cable through the headband joins them. It cannot be replaced without rebuilding the headband.

**Decision.** Replace both boards. Because we own both ends of the 14-wire cable, we choose what each wire carries, so Sony's unknown cable pinout stops mattering.

| | Replace both (chosen) | Replace MAIN L only, keep Sony's SUB R |
|---|---|---|
| Unknowns | Connector part numbers only | Sony's cable pinout, the protocol of Sony's touch MCU, how its charger is controlled |
| "Works while charging" | Ours to design | Depends on reverse-engineering Sony's board |
| Cost | Two PCBs, two assembly orders | One |
| Firmware | ESP32 only | ESP32 plus a reverse-engineered protocol |

**Consequence.** Two boards in one KiCad project. Sheet 1 shows the SUB R block, its relay connector J801, the cable W1, MAIN L's relay connector J1 and the MAIN L blocks, wire for wire.

- **The cable is a symbol, W1.** It is marked "not on a board, not in the BOM": it documents the donor harness and is the only thing that joins the two boards.
- **The two boards share no net.** SUB R's ground and system rail are named GND_R and VSYS_R. Electrically they are GND and VSYS, but only through the cable. With one shared name KiCad would ask for a copper connection between two separate boards forever.
- **Each relay connector is drawn with both sides of its contacts**: board side towards the circuit, mating side towards W1. KiCad compares symbol pins by number and so reports these two symbols as "different from the library". Those two warnings are excluded in the project file, with a comment.
- **One PCB file holds both boards.** MAIN L has an outline and a placement. SUB R has a provisional outline only (traced from an XM3 photo, scale guessed, see [layout notes](layout/main-l-layout.md#sub-r-outline)): its 64 footprints sit in a grid below until the right-cup board can be measured. When both are routed, each board is exported on its own for ordering (JLCPCB charges extra for two designs in one file).

## D2. Where the ESP32 lives, and what that does to USB

The USB-C port is in the right cup. The ESP32-S31 module (18 × 25.5 mm) only fits on the left board: the right board is a 10 to 16 mm wide crescent beside the battery.

| | ESP32 on MAIN L, left (chosen) | ESP32 on a new right-cup board |
|---|---|---|
| Fit | Known outline, same place Sony put its radio and antenna | Unknown cavity. The module is wider than the stock board |
| USB | D+/D− run through about 40 cm of thin unshielded wire. Expect Full-Speed only | Short, proper 90 Ω pair: High-Speed |
| Audio | Codec next to the ESP32, as in the stock design | Digital audio would have to cross the headband |
| Cable budget | 14 wires are just enough (table below) | Also just enough, but everything on the left then needs an I/O expander |

**Accepted (2026-12-20): Full-Speed is plenty.** The paragraph below is kept for the numbers.

**Why you should care.** USB headset (48 kHz both ways) and the serial config port work fine at Full-Speed. Mass storage does not: about 1 MB/s, so the README's "10 GB in minutes" becomes about 3 hours. Mitigations in rev A: none in hardware. The practical answers are Wi-Fi sync (the S31 has Wi-Fi 6) or taking the card out. The schematic also has a DNP option to route USB to the ESP32's Full-Speed-only pins, in case the ROM bootloader misbehaves trying High-Speed on this cable.

**What would change my mind.** A real teardown showing that an 18 mm wide module fits in the right cup. Then the right board becomes the brain and USB is High-Speed.

### The 14 wires

| Wire | Signal | Wire | Signal |
|---|---|---|---|
| 1, 2 | VSYS (battery / USB power, always live) | 9 | SUB_INT_N (open drain: plugging USB wakes the left board) |
| 3, 4 | GND | 10, 11 | Right driver + and − (differential) |
| 5, 6 | USB D+, D− | 12 | Right feedforward mic |
| 7, 8 | I2C SDA, SCL (100 kHz) | 13 | Right feedback mic |
| | | 14 | Mic ground return |

The right-side mic signals travel next to USB and I2C. Sony's design does the same, but with a quieter bus. Expect to keep I2C traffic low while ANC runs.

## D3. Aux input: through an ADC, works only when powered

**Accepted (2026-12-20):** aux only works while the headphone is on.

**Decision.** Aux goes jack → small stereo ADC (ES7243E) → ESP32 → codec, so EQ and ANC apply to it. There is no path from the jack to the drivers that works without power.

**Why not leave the jack wired to the drivers all the time?** Because the codec's amplifier is wired to the same drivers, and the two would fight:

- The codec drives each driver differentially: both driver wires carry signal, neither is ground. The jack is ground-referenced. Wiring them together shorts one amplifier output per ear to the cable's ground.
- With the headphone on, the amplifier (a fraction of an ohm) and the phone at the other end of the cable would drive each other.
- With the headphone off, the unpowered codec's outputs clamp anything above about 0.3 V, so loud passages distort.

So a bypass needs something that disconnects the amplifier: a relay (two of them, 10 × 6.5 × 5.65 mm each, on a board whose tallest stock parts are about 2 mm) or analog switches that pass audio with no supply, which are rare and were not verified.

**What the bypass would buy:** wired listening with a flat battery, and nothing else. With the battery at 1 % the powered path already works, and it works while charging.

**If it is ever wanted:** the jack and driver wires are hand-soldered, so a small relay board can go in line with them later. Test pads for the aux and driver lines are on MAIN L.

## D4. ANC codec: one ADAU1787

| | ADAU1787 (chosen) | 2 × ADAU1860 | JieLi AC7006, Renesas DA7414 |
|---|---|---|---|
| Channels | 4 ADC + 2 DAC: both ears in one chip | 3 ADC + 1 DAC each: two chips | not evaluated in depth |
| Documentation | Full register and filter-memory map in the datasheet | 30-page datasheet, no register map | closed SDK / datasheet not public |
| Mic inputs | 4 analog + 4 PDM: matches the donor's 4 electret ANC mics + 3 digital call mics exactly | more, with better SNR | |
| Price, stock (Dec 2026) | about $8 at LCSC but **0 in stock**, about $22 at DigiKey | $12.92 each at LCSC, 68 in stock | $0.46 (AC7006) |
| Package | 42-ball WLCSP, 0.35 mm pitch | two 56-ball WLCSPs | |

**Costs you should know about.**

- **Sourcing.** Like the ESP32-S31, it has to be bought elsewhere and consigned to JLCPCB, or ordered through their global sourcing.
- **PCB cost and risk.** A 0.35 mm WLCSP cannot be fanned out with tracks between pads. It needs vias in the pads. JLCPCB includes filled via-in-pad on 6-layer boards, so MAIN L is 6 layers. No blind or buried vias. This sits at the edge of what JLCPCB makes: 0.20 mm lands, a 0.10 mm solder-mask web (their minimum, green mask only), ENIG finish required, and their smallest via pad (0.25 mm) is larger than the land, so the lands that carry a via grow and the gap to the neighbours drops to about 0.10 mm. Expect to ask JLCPCB to confirm before ordering, and expect the first batch to be a yield experiment.
- **Openness.** Filter coefficients are plain numbers at documented addresses, so tuning can be done with open tools. The routing program inside the fast path ("which block feeds which") is only produced by ADI's free but closed SigmaStudio. Plan: export it once and ship it as a 64-word blob.
- **Mic bias.** The codec provides at most 1.63 V of bias. The stock value is unknown. If Sony's capsules need more, the bias resistors change, not the board.

**Kept on 2026-12-20, after looking at what JLCPCB stocks.** Nothing in stock does the same job:

| Part at JLCPCB | Stock, price (20 Dec 2026) | Why not |
|---|---|---|
| ADAU1787 | 0 in stock | the chosen part: bought at DigiKey and sent in |
| ADAU1772 (QFN-40) | 26 in stock, $12.34 | easy to solder, but an older, slower ANC path and two fewer mic inputs than the donor needs. Datasheet not re-read: check before relying on this |
| ADAU1777 (WLCSP) | 73 in stock | same family as above, still a WLCSP: no gain |
| ADAU1860 | 68 in stock, $12.92 | one ear per chip, no public register map |
| Everest ES8389 (QFN-24) | 13,516 in stock, $0.87 | an ordinary audio codec: no low-latency filter path, so no ANC |
| JieLi AC7006 | in stock, $0.46 | a Bluetooth chip with ANC inside, no public documentation: it would replace the ESP32, not the codec |

No Chinese part with a documented low-latency ANC path was found in stock. If one turns up, the codec sits on its own sheet (5) and can be swapped without touching the rest.

## D5. Voice mics and level shifting

- The three call mics are believed to be digital (PDM) at 1.8 V, on one flex. They go to the codec's digital mic inputs and reach the ESP32 over the same I2S link as everything else. No extra chip. **Assumed:** if they turn out to be analog, rev A has no input for them.
- The ESP32-S31 module's pins are 3.3 V only and the codec's are 1.8 V only, so there is a small level shifter on I2S and one on I2C. Two extra parts on a crowded board, no way around it with this module.

## D5b. Proximity (wear) sensor on the 1.8 V bus

The donor's wear sensor is on its own 6-wire flex. Its part number is unknown, and Sony's logic around it is 1.8 V. So it is powered from the codec's 1.8 V rail and talks over the 1.8 V side of the codec's I2C level shifter, with a one-transistor level shifter on its interrupt line.

- Buys: an unknown 1.8 V part is never exposed to 3.3 V, and an unpowered sensor cannot hang the bus shared with the charger and the touch controller.
- Costs: wear detection only works while the audio rail is on. That is fine while the headphone is in use, but it cannot wake the headphone from standby.
- **Assumed:** the flex pinout and that the sensor is a 1.8 V I2C part. A DNP resistor allows a 3.3 V supply if it is not.

## D6. Power

| Choice | Buys | Costs | Alternative |
|---|---|---|---|
| **BQ25180** linear charger with power path, on SUB R | No switching noise near the ANC mics. Everything runs from USB while charging | Tiny 8-ball package. Gets warm: charge current set to 400 mA (about 3 h). Needs firmware to charge at more than 10 mA | BQ24074: charges with no firmware at all, no status over I2C |
| **MAX17048** fuel gauge | No sense resistor, 3 µA | Estimates from voltage only, no current reading | BQ27421 (Sony's choice), more accurate, more parts |
| **TPS63802 buck-boost** for 3.3 V, on MAIN L | Uses the whole battery, rides through voltage dips on the long thin cable | A 2 MHz switcher on the same board as the codec. A GPIO forces fixed-frequency mode while ANC runs | LDO: silent, but the radio browns out below about 3.5 V battery, wasting a third of the cell |
| **TPS7A20** low-noise LDO for the codec's 1.8 V | Clean analog rail, switched off by the ESP32 when audio is off | About 150 mA peak burned linearly from 3.3 V | none worth it |
| Soft power latch on MAIN L | About 10 to 15 µA when off, plus about 7 µA for the charger and gauge on SUB R. Power button or plugging USB starts the board with no firmware involved | No hardware long-press reset: a hung ESP32 is recovered by the charger's 40 s watchdog. The board cannot switch off while the button is held. It starts once when the battery is first connected | RC reset on the button later |

Estimated battery life on the donor's 1100 mAh cell: 8 to 10 h with Bluetooth and ANC, 12 to 14 h for SD playback with the radio off. Estimates, not measurements. The stock XM4 does about 30 h: the S31 is a Wi-Fi-class chip and this is the price.

## D7. Touch: an I2C trackpad controller, buttons as the fallback

**Decided (2026-12-20, second pass): try touch with an Azoteq IQS550 on SUB R. The two left-cup buttons stay able to do everything.** An earlier pass the same day had dropped touch altogether.

Sony reads the panel with a second microcontroller next to the battery. Rev A does not: the IQS550 scans the electrodes itself and reports taps and swipes over I2C. It sits on the bus that already carries the charger and the fuel gauge, and shares the wake wire, so **the 14 cable wires do not change**. It is drawn on sheet 9.

| | IQS550 (chosen) | Microchip ATMXT336UD | Microcontroller (Sony's way) |
|---|---|---|---|
| Lines | 15 transmit × 10 receive | more | any |
| Price, stock at JLCPCB (20 Dec 2026) | $2.03, **0 in stock** | $6.45, 32 in stock | about $1 |
| Firmware | Azoteq's image, loaded by the ESP32 over I2C | closed configuration tool | ours to write: a second firmware |
| Package | QFN-48, 7 × 7 mm, 0.5 mm pitch | BGA | QFN |

**What is on sheet 9.**

- The controller with its five capacitors, and a 3.3 V regulator of its own (1 µA). SUB R only has the battery rail, 3.0 to 4.6 V, and the chip's limit is 3.6 V.
- A 22-contact flex connector for the donor panel, drawn as 10 receive + 10 transmit + 2 ground. **This is a placeholder**: see below.
- One transistor that turns each "data ready" edge from the controller into a 1 ms low pulse on the wake wire. A resistor (R852) disconnects it if polling is preferred.
- Test pads on reset, programming and data-ready.

**What it costs, and what can go wrong.**

- **The panel may not be usable.** Nobody has published the connector, the pinout or the electrode pattern of Sony's touch panel. The IQS550 needs a grid: one set of electrodes as rows, another as columns. If Sony's panel is something else (a few large pads, for example), the controller needs a new flex electrode, which is not designed. This is teardown item 8 in D9, and it decides whether touch works at all.
- **The chip ships blank.** It holds a bootloader only. The ESP32 has to load Azoteq's IQS5xx-B000 image, with the panel settings exported from Azoteq's PC tool, through the chip's I2C bootloader at first boot. That loader is firmware to write. The image is Azoteq's and its licence is not treated as a constraint (decided 2026-12-20): use it to get going, and replace it with our own firmware for the chip if it ever gets in the way. Writing our own means reverse-engineering an undocumented microcontroller behind the bootloader, so that is real work, not a formality.
- **Stock.** JLCPCB lists the part but had none on 20 December 2026: pre-order, or buy elsewhere and send it in.
- **Standby drain.** The controller is always powered, because no cable wire is free for an enable. The firmware must put it in suspend before power-off: 1.4 µA with the regulator, against about 7 µA for the rest of SUB R. Left running by a firmware bug it draws 0.1 to 4 mA: at worst an empty battery in about two weeks.
- **Board space.** 19 more parts on SUB R, the largest 7 × 7 mm. SUB R has no placement yet, so whether they fit is open.
- **Bus noise.** The I2C wires share the headband cable with the right ear's audio. The controller is set to speak only when a gesture happens.

**Without it.** If the block is not fitted, or the panel turns out unusable, nothing else changes: play, pause, volume and skip are multi-press and long-press gestures on the power and CUSTOM buttons. It is worth deciding that gesture map early either way.

**Also changed when Sony's microcontroller went away** (first pass, still true):

- **Charge light.** The red LED by the USB port is lit whenever USB power is present. Charging and full are shown by the two LEDs on the left cup.
- **Charger and gauge alerts.** Their interrupt pins go to test pads. The ESP32 polls both chips over I2C about once a second.

Datasheet facts above (supply range, line count, blank parts, currents, 0x74 address) were read from Azoteq's IQS5xx-B000 datasheet, revision 2.1.

## D8. microSD on MAIN L

A push-push socket (Hirose DM3AT, about 14 × 15 mm) on the left board, on the SDIO pins the S31 dictates. It takes roughly a sixth of one side of the board. Whether the card is reachable without opening the cup is unknown until a real teardown. If it is not, cards are loaded over USB or Wi-Fi, and D2 makes USB slow.

## D8b. Layout status: outline traced, parts placed, not routed

What exists for MAIN L ([details](layout/main-l-layout.md)):

- **Outline** traced from a flat teardown photo: 31.9 × 36.6 mm, five holes, good to about 1.1 mm. Top and bottom photos agree within 0.33 mm.
- **Stack-up and rules**: 6 layers, 0.8 mm, through vias only, JLCPCB limits.
- **All 244 MAIN L footprints imported** from the schematic, parity clean. (The 64 SUB R footprints are in the same file, set aside below the board.)
- **A placement study**, parts on both sides, connectors and wire pads at the stock positions.

**First verdict: the full parts list did not fit.** With every test pad and option, 57 footprints had no place: 41 test pads' worth of debug access, 20 not-fitted options and the BOOT switch were competing with the microSD socket.

**Update 2026-12-20: production and dev board are split, and production fits.**

- **Branch `devboard`** keeps the complete schematic: every test pad, every not-fitted option, the BOOT switch. It is meant for a 100 × 100 mm bring-up board with four mounting holes. That board is not laid out yet.
- **Production (this branch)** keeps the same schematic, but 57 symbols are marked "not on board": 36 of the 41 test pads, the 20 not-fitted options and the BOOT switch. The circuit and the nets are identical on both branches, so a fix made on one applies cleanly to the other.
- **What production keeps for flashing and recovery:** pads for +3V3, EN, BOOT, UART RX and TX.
- **Result:** all 187 MAIN L parts have a place, microSD socket included.
- **Switching:** `python scripts/layout/variant.py production` or `devboard` sets those flags. Nothing else differs between the two branches' schematics.

**The board is 4 mm longer than Sony's (decided 2026-12-20).** The bottom edge, where the wire pads are, moves out by 4 mm: 31.9 × 40.6 mm instead of 31.9 × 36.6 mm. Fill drops from 84 % / 81 % to 76 % top and 72 % bottom, which leaves room to route.

- **Why that edge:** teardown photos show free cup floor below the stock board. The right edge is the antenna, next to the cup wall, and the left and top edges carry connectors.
- **What stays put:** the holes, connectors and wire pads are at Sony's positions, because the donor cables are that long. The donor wires therefore cross the added strip on the top side; parts in the strip go underneath.
- **What is not known:** whether a post, vent or the feedback mic sits under that strip. It is one number (`GROW_BOTTOM` in `scripts/layout/outline_from_photo.py`); set it to 0 for the stock outline and re-run the placement.

Five courtyards still overlap the radio module's (two flex connectors and three wire pads, all at Sony's positions). One-sided assembly remains impossible.

**I did not route it, on purpose.** The outline is uncertain by more than a connector pitch and every donor pinout is a guess. A routed board today would be redone after the first real teardown. The scripts that produced the outline, import and placement are re-runnable, so that work is not lost.

The module is 3.1 mm tall where Sony's parts are about 2 mm: if the cavity does not allow that, the alternative is the bare ESP32-S31 chip with its own antenna design, which costs the pre-certified radio.

The fabrication files in `exports/` (Gerbers, placement) come from this unrouted study. **Do not order them.**

## D9. What is assumed about the donor

> [!WARNING]
> **Nothing in this table has been measured.** Work through it with a multimeter and calipers on a real unit before ordering. For each connector: count the contacts, measure the pitch, note which side the contacts face, and buzz out every pin against the net it is drawn on. A swapped power pin can destroy the donor's parts.

**Checklist, in the order to do it:**

1. Relay cable: wire order at both ends (1:1 or mirrored), which wires are thick, resistance of the power pair.
2. Battery plug type and polarity; thermistor flex (J807) pinout and resistance at room temperature.
3. USB daughterboard flex (J809): which contacts are VBUS, GND, D+, D−, CC1, CC2, LED; resistance from CC1 and CC2 to ground.
4. Button flex (J2), call-mic flex (J3), proximity flex (J4): pinout, supply voltage on the stock board while running.
5. Wire pads: which pad is which driver, mic and shield wire, in board order.
6. ANC mic bias voltage on the stock board while running.
7. Board outlines, hole positions and the free height above and below both boards.
8. Touch panel flex: connector type, number of contacts, which are rows, columns, ground or shield, and whether the electrodes form a row / column grid at all (J851 on sheet 9 is a placeholder, D7).

| Item | Status |
|---|---|
| Board outlines | MAIN L estimated from a flat photo at about 17.5 px/mm: 32.3 × 36.6 mm, ±1.5 mm. SUB R traced from one photo of an **XM3** board with a guessed scale: 63 × 37 mm, ±6.6 mm |
| Relay cable connector | 14 pins at about 0.8 mm, looks like JST SUR. Brand not confirmed |
| Button, call-mic, proximity, USB and thermistor flexes | Pin counts from photos or the manual. **Pinouts invented.** Each has a note on the schematic |
| Solder pads (drivers, ANC mics, jack, NFC) | Count matches the manual. Order on the board unknown |
| ANC mics | Analog electret capsules (service manual). Bias voltage unknown |
| Drivers | About 16 Ω (from the wired, power-off spec) |
| Battery | 1100 mAh with its own protection board. Connector type unknown |
| USB daughterboard | Carries the receptacle and Sony's protection parts. Whether it already has CC resistors is unknown, so ours are DNP |
| Cavity height | Unknown. The S31 module is 3.1 mm tall, the stock parts about 2 mm |

## Changes to the README brief

The README's feature list is updated to match what was accepted on 2026-12-20:

- "USB 2.0 High-Speed: a 10 GB library in minutes" → Full-Speed (D2).
- "3.5 mm aux: passive bypass when the battery is dead" → aux works when powered (D3).
- "Touch panel" → two buttons do everything; touch is an optional I2C controller on SUB R (D7).
- "A board" → two boards (D1).
- Battery is 1100 mAh, not 1000.
