# OpenHeadphone

**An open-source replacement board that turns an existing headphone shell into an open headphone: modern Bluetooth (Classic + LE Audio), proper call mic, ANC, offline music from a microSD card, and USB-C that is a headset, a config port and a music drive at the same time, all of it still working while charging.**

> **About this page.** As you might have noticed, this page is AI-written. This project is my little attempt at **VibePCB design**: I get to keep only the fun part, delegate the boring one, and maybe we all get something nice out of it.
>
> Expect the research to be broadly right but not gospel. Every number below was gathered in **December 2026**. Anything marked *estimate* is a guess, not a quote. Check before you spend money. Corrections are very welcome.

**Status: research / design phase.** Nothing has been built yet. This README is the design brief.

---

## The board so far

> [!NOTE]
> **This is the `devboard` branch.** Same circuit as the production branch (`rev-a-schematic`), with every test pad, every not-fitted option and the BOOT switch on the board. It is meant for a 100 × 100 mm bring-up board with four mounting holes, which is not laid out yet: the PCB file here still uses the headphone outline, so the debug parts have no place on it.

> [!WARNING]
> **Do not order boards before a real WH-1000XM4 has been opened and measured.** Every donor connector pinout, every wire-pad position and the board outline are assumptions taken from photos. A wrong pin order can put battery voltage on a signal line. The checklist is [D9 in docs/decisions.md](docs/decisions.md#d9-what-is-assumed-about-the-donor).

The schematic of rev A is drawn: [PDF, 9 sheets](exports/OpenHeadphone_schematic.pdf). It is two boards in one KiCad project, because the XM4 is built that way ([why](docs/decisions.md)):

| Board | Where | What is on it | Sheets |
|---|---|---|---|
| **MAIN L** | Left cup, 32 × 41 mm (4 mm longer than Sony's board) | ESP32-S31 module, ADAU1787 ANC codec, microSD, aux ADC, 3.3 V and 1.8 V rails, power latch | 2 to 7 |
| **SUB R** | Right cup, next to the battery | Charger with power path, fuel gauge, USB-C flex, battery, touch controller | 8 and 9 |

Sheet 1 shows both boards and the 14-wire headband cable between them. The schematic passes KiCad's electrical rules check (two accepted exclusions, explained in the decisions document). Nothing has been built, and every donor connector pinout is still an assumption from photos.

**Read [docs/decisions.md](docs/decisions.md) first.** It lists every trade-off made on the way. Three changed the original brief and are accepted: USB runs at Full-Speed, aux works only when the headphone is powered, and the two buttons are the main controls, with touch as an option whose panel wiring is still unknown. The left board is drawn 4 mm longer than Sony's so that everything fits; that extra length still has to be checked in a real ear cup.

The MAIN L board has an outline traced from teardown photos and a placement study in which every part has a place, but it is **not routed** ([layout notes](docs/layout/main-l-layout.md)). The Gerber and placement files below come from that study: **do not order them.**

### What a board set costs

Price per set (MAIN L + SUB R, both assembled), in US dollars, from prices read on 20 December 2026. The smallest order JLCPCB assembles is 2.

| Per set, when ordering | 2 | 10 | 100 | 1000 |
|---|---|---|---|---|
| Parts from JLCPCB's own library (about 55 lines) | 14.69 | 13.03 | 10.48 | 9.16 |
| ESP32-S31-WROOM-1 module (DigiKey, sent to JLCPCB) | 8.43 | 7.32 | 6.39 | 5.63 |
| ADAU1787 ANC codec (DigiKey, sent to JLCPCB) | 29.43 | 23.75 | 21.31 | 21.31 |
| Bare PCBs (6-layer MAIN L, 4-layer SUB R, ENIG) | 58.71 | 13.90 | 2.25 | 0.53 |
| Assembly, one-off fees per order (setup, stencils, fixtures, loading 69 part types) | 135.29 | 27.06 | 3.20 | 0.57 |
| Assembly, per board (solder joints, X-ray of the two BGA parts) | 4.48 | 4.48 | 2.18 | 1.70 |
| Handling of the two parts sent in | 5.00 | 1.00 | 0.55 | 0.54 |
| **Total per set** | **about 256** | **about 91** | **about 46** | **about 39** |
| Order total | about 512 | about 905 | about 4,640 | about 39,400 |

What the numbers are and are not:

- **Not included:** shipping (roughly $20–40 by courier for a small order), import VAT and duties, the donor headphone.
- **Fetched, not quoted.** Part prices come from JLCPCB's parts library and DigiKey, board prices from JLCPCB's online calculator, assembly fees from JLCPCB's published fee table. No real assembly quote exists yet: the board is not routed.
- **Assembly is JLCPCB's "Standard" service**, not the cheaper "Economic" one. The 0.35 mm codec, the 0.4 mm charger, the 0.8 mm board thickness and two-sided assembly each force it. That is why the one-off fees are about $260 per order.
- **The codec is a third of the cost at quantity.** It is not in JLCPCB's library and LCSC has none, so the price is DigiKey's ($21–29). LCSC lists it at $5–8 when it has stock, which would bring a set to about $24 at 1000.
- **The boards must be panelised** (JLCPCB's Standard service needs 70 × 70 mm or more). The board prices above are for loose boards; the panel price was not quoted.
- **One connector limits a large order today:** the 14-pin relay connector (2 per set) has 19 pieces in JLCPCB's stock, enough for 9 sets. More needs a pre-order.
- **The touch controller is in these numbers** (about $2.30 of parts per set, $2.03 of it the Azoteq IQS550). JLCPCB lists it but had none in stock on the day: it needs a pre-order. Leaving the touch block off saves about $7 per set at 2 and about $2.50 at 100.

### 3D view

| Top | Bottom |
|---|---|
| ![Top side 3D render](exports/OpenHeadphone_3d_top.png) | ![Bottom side 3D render](exports/OpenHeadphone_3d_bottom.png) |

### Exports

Regenerated automatically by the [export workflow](.github/workflows/export.yml) on every push to `main` that changes the design:

* [Schematic (PDF, both boards)](exports/OpenHeadphone_schematic.pdf)
* [Layout (PDF, one page per layer)](exports/OpenHeadphone_layout.pdf)
* [3D model (STEP)](exports/OpenHeadphone.step), with only the parts placed on the board
* [3D render, top](exports/OpenHeadphone_3d_top.png) / [bottom](exports/OpenHeadphone_3d_bottom.png)
* JLCPCB fabrication files:
  * [Gerbers + drill files (zip)](exports/OpenHeadphone_gerbers.zip). The layer count is read from the board.
  * [BOM (CSV)](exports/OpenHeadphone_bom.csv): Comment, Designator, Footprint, LCSC Part #, Quantity
  * [Placement / CPL (CSV)](exports/OpenHeadphone_cpl.csv): Designator, Mid X, Mid Y, Rotation, Layer. Only the parts in the BOM.

  Bottom-side rotations are converted to JLC's convention (180 − KiCad angle), because KiCad mirrors bottom parts and JLC does not.

To run the same export locally (KiCad 10):

```sh
scripts/export.sh
# Windows, Git Bash:
KICAD_CLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" \
KICAD_PYTHON="/c/Program Files/KiCad/10.0/bin/python.exe" scripts/export.sh
```

### Repository layout

```
OpenHeadphone.kicad_pro/.kicad_sch/.kicad_pcb/.kicad_dru   KiCad 10 project
fp-lib-table, sym-lib-table      project libraries (${KIPRJMOD}/lib/...)
lib/README.md                    library license (CC BY-SA 4.0) and where each part comes from
lib/openheadphone_jlc.kicad_sym  symbols (ESP32-S31-WROOM-1, ...)
lib/openheadphone_jlc.pretty/    footprints
lib/openheadphone_jlc.3dshapes/  STEP models, vendored so CI renders them
datasheets/                      PDFs + INDEX.csv (file, value, LCSC, references)
docs/                            design notes, part notes, teardown worksheets
exports/                         generated by CI, don't edit by hand
main_*.kicad_sch                 MAIN L sub-sheets (power, MCU, microSD, codec, audio IO, aux)
sub_r.kicad_sch                  SUB R sub-sheet (battery, charger, gauge, USB flex)
scripts/layout/                  outline, netlist import, placement and production/devboard variant scripts
scripts/export.sh                kicad-cli exports (PDF, STEP, renders, JLC files)
scripts/jlc_package.py           Gerber zip + JLC BOM/CPL
scripts/onboard_board.py         board copy without off-board parts (for STEP/renders)
.github/workflows/export.yml     runs export.sh on every design change
LICENSE, NOTICE, LICENSES/       per-folder licenses, see License and trademarks
```

Notes on the S31 parts (how the footprint was made, pin map, what to check before ordering): [docs/parts/esp32-s31-wroom-1.md](docs/parts/esp32-s31-wroom-1.md).

---

## Table of contents

- [The board so far](#the-board-so-far)
- [TL;DR](#tldr)
- [Why: the gap](#why-the-gap)
- [The idea: a drop-in board for an existing shell](#the-idea-a-drop-in-board-for-an-existing-shell)
- [Features](#features)
- [How it works](#how-it-works)
- [Key design decisions and trade-offs](#key-design-decisions-and-trade-offs)
- [Hardware details](#hardware-details)
- [Firmware](#firmware)
- [Hearing enhancement mode](#hearing-enhancement-mode)
- [Manufacturing and distribution](#manufacturing-and-distribution)
- [Cost estimate](#cost-estimate)
- [Beyond the XM4: other shells](#beyond-the-xm4-other-shells)
- [How open is "open"?](#how-open-is-open)
- [Risks and open questions](#risks-and-open-questions)
- [Roadmap](#roadmap)
- [Prior art and references](#prior-art-and-references)
- [Contributing](#contributing)
- [License and trademarks](#license-and-trademarks)

---

## TL;DR

- **The problem:** no (open-source) headphone combines good ANC, a good call mic, modern Bluetooth, offline SD playback, and a USB-C port that acts as a headset and a music drive and keeps everything working while charging.
- **The approach:** don't build a headphone. Reuse a well-designed, widely available one (first target: **Sony WH-1000XM4**) and replace only the electronics with an open **drop-in PCB**.
- **The brain:** an **ESP32-S31** for Bluetooth Classic + LE Audio, SD, USB and DSP, next to a **dedicated ANC codec** that runs the microsecond-latency noise-cancelling path in hardware. Sony and Bose split the work the same way.
- **The distribution:** KiCad sources, plus a ready-to-upload **JLCPCB zip per variant** built by CI. Download, upload, order, swap the board, flash from the browser. Pooled orders for everyone else.
- **The big unknown:** ANC tuning. Everything else is known engineering, just a lot of it. Lets see how far claude can go :)

---

## Why: the gap

What exists today (December 2026), against the few things I want: **LE Audio, a good mic, ANC, SD playback, USB file transfer, a USB headset (speaker + mic), and use while charging over USB.**

| Project | Type | Bluetooth | Mic | ANC | SD playback | USB file transfer | USB headset (speaker + mic) | Use while charging | Openness |
|---|---|---|---|---|---|---|---|---|---|
| [OpenEarable 2.0](https://open-earable.teco.edu/) | Earbuds (research) | ✅ LE Audio (nRF5340) | ✅ | ❌ | ✅ WAV | ? | ? | ? | Fully open. About €2.3k dev kit |
| [PineBuds Pro](https://pine64.org/documentation/PineBuds_Pro/) | Earbuds | Classic only | Average | ✅ | ❌ | ❌ | ❌ | ❌ (charge in case) | Partly open (relies on binary blobs) |
| [Ploopy Headphones](https://ploopy.co/headphones) | Over-ear | ❌ wired USB | ❌ | ❌ | ❌ | ❌ | 🟡 speaker only (USB DAC) | ✅ (USB-powered, no battery) | Fully open |
| [Homebrew Headphones](https://homebrewheadphones.com/) | Over-ear, 3D printed | Old CSR8645 module | Basic | ❌ | ❌ | ❌ | ❌ | ? | Shell open |
| [open-anc-headphones](https://github.com/ElryanTheExplorer/open-anc-headphones) | Sony XM4 shell | Wired USB | ? | 🟡 early experiment | ❌ | ❌ | ? | n/a (wired) | Open, very early |
| Cheap JieLi "TF card" headphones | Commercial | Classic | Poor | Rarely | ✅ | ? | ? | ? | Closed |
| Premium ANC (Sony, Bose, Apple) | Commercial | ✅ | ✅ | ✅ | ❌ | ❌ (no storage) | 🟡 newer flagships only (e.g. Bose QC Ultra 2nd gen) | 🟡 varies (see below) | Closed |
| **OpenHeadphone (target)** | Over-ear, drop-in board | ✅ Classic + LE Audio | ✅ multi-mic DSP | ✅ hybrid | ✅ | ✅ USB drive (Full-Speed) | ✅ 48 kHz both ways | ✅ everything, Bluetooth included | Open (see [How open is "open"?](#how-open-is-open)) |

*? = not checked.*

"Use while charging" is surprisingly inconsistent, even in premium models:
- The stock **Sony WH-1000XM4** (our donor) [cannot even be turned on while charging](https://helpguide.sony.net/mdr/wh1000xm4/v1/en/contents/TP0002752841.html).
- The **Bose QC Ultra 2nd gen** plays USB-C audio while charging, but [Bluetooth is disabled while charging](https://www.bose.co.uk/en_gb/support/articles/HC2482/productCodes/QCUH2-HEADPHONEARN/article.html).

The gap is real on three fronts:

1. **Open-source headphones:** nothing combines ANC + modern Bluetooth + SD + a USB headset and drive.
2. **Commercial headphones:**
   - I found no reviewed ANC headphone with microSD playback. The ones with a TF slot have weak or no ANC.
   - USB audio only appears on the newest flagships, and none of them doubles as a music drive.
   - Use while charging ranges from "not at all" to "USB only".
3. **Replacement boards:** open drop-in boards exist for other devices (e.g. [MiciMike for the Google Home Mini](https://www.crowdsupply.com/micimike-rev-devices)), but none for headphones.

### Who it's for

- **XM4 owners** with a worn battery, a mediocre call mic, or Sony software support ending: a second life instead of e-waste.
- **People who want music without a phone:** gym, running, flights, travel, kids, privacy.
- **Remote workers:** a real USB headset at the desk (plugged in and charging all day), Bluetooth on the go.
- **People with mild hearing loss** who won't buy hearing aids: a "conversation boost" mode.
- **Tinkerers and the privacy-minded:** no account, no cloud app, everything adjustable, firmware that never stops getting updates.

Honest counterpoint: for an average buyer, a used XM4 or a ~$100–200 budget ANC headphone already covers about 80% of the needs. This project is for the other 20%.

---

## The idea: a drop-in board for an existing shell

Making headphones is mostly mechanics and acoustics: shells, hinges, headband, pads, cup volume, mic placement, sealing. That is exactly the part that is expensive and slow for an open project. So:

- **Keep** the donor's shell, drivers, mics, buttons, pads, headband, battery and USB-C port.
- **Replace** the electronics with an open board that mates with the donor's existing ribbon cables.
- **Users** keep (or buy used) the headphone and only swap the board. That also avoids the legal mess of reselling branded hardware, and nobody ships lithium batteries.

### Why the Sony WH-1000XM4 first

| | Sony WH-1000XM4 | Bose QC35 II (owned, kept as backup) |
|---|---|---|
| USB-C | ✅ already there, no enclosure mods | ❌ micro-USB |
| Stock USB features | Charging only, and [can't be turned on while charging](https://helpguide.sony.net/mdr/wh1000xm4/v1/en/contents/TP0002752841.html). The board adds USB headset + drive + use while charging | Charging only |
| Internal connections | Ribbon cables between boards | More hand wiring |
| Mics | About 7 per teardowns, incl. a 3-mic voice array and ANC feedforward/feedback mics | Fewer. Only one voice mic |
| Spare parts | Pads about $16 (Sony partner) / £15.99 (iFixit), hinge $29.99, 1000 mAh battery $29.99 | Pads $9–28, headband kits, used housings |
| Documentation | Service manual and exploded diagrams circulate. iFixit guides | iFixit teardown, left-cup pinout gist |
| Used price | about $127–190 (US), from about €124 refurbished (EU) | about $130–200 refurbished |
| Original ANC chip | Sony QN1 (CXD90050) | Bose / ADI parts |

The XM4 also already has an [open-anc-headphones](https://github.com/ElryanTheExplorer/open-anc-headphones) experiment using it as a chassis, so there is someone to compare notes with.

---

## Features

Target feature set, with the version I'd expect each to land in:

| Feature | Notes | Target |
|---|---|---|
| **Bluetooth Classic** (A2DP, AVRCP, HFP) | Works with every phone, iPhone included | v0.1 |
| **Bluetooth LE Audio** (LC3, unicast; Auracast later) | Better calls, stereo music while the mic is on (where the host supports it) | v0.1 (preview) |
| **Offline music from microSD** | MP3 / FLAC / Opus / WAV, no phone needed | v0.1 |
| **USB file transfer** | The SD card shows up as a USB drive. Full-Speed (about 1 MB/s): a few seconds per song. The USB port and the ESP32 are in different ear cups | v0.1 |
| **USB headset (speaker + mic)** | USB Audio Class 2, 48 kHz both ways. Best quality for desk video calls, no Bluetooth compromise | v0.1 |
| **USB-C composite device** | Both of the above + a serial port for config, all on one cable at the same time | v0.1 |
| **Works while charging** | Charger with power path: **every** mode keeps working while plugged in (Bluetooth, ANC, USB headset, SD playback). The stock XM4 can't even turn on while charging | v0.1 |
| **3.5 mm aux input kept** | Routed through the codec so ANC/EQ still work. Works only while the headphone is powered | v0.1 |
| **Proper call mic** | Multi-mic beamforming + noise suppression on board | v0.1 basic, v0.2 good |
| **Transparency / ambient mode** | Low-latency hardware path | v0.1 |
| **Hybrid ANC** (feedforward + feedback) | Re-tuned for the XM4 acoustics | v0.1 basic, **v0.2 tuned** |
| **SD music keeps full quality during calls**, even on iPhone | SD audio is mixed on the headphone. Only the call goes over Bluetooth | v0.1 |
| **Browser-based config + firmware update** | Web Serial over USB-C. No app to install | v0.1 |
| **Hearing enhancement** ("conversation boost") | Level 1 (EQ'd transparency) then Level 2 (multi-band compression) | v0.3 |
| **Wi-Fi music sync** | The S31 has Wi-Fi 6. Optional | later |
| **Companion USB dongle** | Full-quality wireless headset on any PC, even without LE Audio | later |

### Calls: what to expect

Call quality over Bluetooth depends on what the other side supports:

| Link | Voice codec | Audio range | Music while the mic is on |
|---|---|---|---|
| Classic, fallback | CVSD | 8 kHz sampling ("old phone") | Drops to mono call audio |
| **Classic, wideband (HFP 1.6)** | mSBC | **16 kHz** (≈ HD Voice) | Drops to mono call audio |
| **LE Audio** | LC3 | 32 kHz+ | Stereo possible (e.g. Windows 11 24H2 "super wideband stereo") |
| **USB-C** | none (raw audio) | **48 kHz both ways** | Full quality |
| **SD music during any call** | n/a | n/a | **Full quality, mixed on the headphone** |

Regular cellular calls are about 16 kHz on the network anyway (AMR-WB), so wideband Classic loses little for phone calls. What makes a call sound good is mostly **pickup and processing on the headset** (mic array, beamforming, noise suppression), and that is done on this board whatever the link.

The Bose QC35 II mic is a good example of the problem being real: [RTINGS](https://rtings.com/headphones/reviews/bose/quietcomfort-35-ii-qc35-ii-wireless-2018) calls it *"mediocre… your voice is thin and muffled, especially if you're calling from a noisy setting"*.

---

## How it works

### Architecture: a fast path and a slow path

```
                 ┌───────────────────────────────────────────────┐
 ANC mics ──────►│  ANC CODEC: fast hardware path (≈ 5–25 µs)    │────► drivers
 (FF + FB)       │  ANC / transparency filters, mixing, amp      │
                 └───────▲──────────────────────────────┬────────┘
            filter sets  │ I2C/SPI          I2S / TDM   │ voice mics, aux in
                         │                              ▼
                 ┌───────┴───────────────────────────────────────┐
 microSD ───────►│  ESP32-S31: slow path (ms latency is fine)    │◄──── USB-C (FS)
 buttons ───────►│  Bluetooth Classic + LE Audio, SD decode,     │       UAC2 + CDC + MSC
                 │  call DSP (beamforming, NS, AEC), modes,      │
                 │  adaptive ANC, hearing processing, USB        │◄──── Wi-Fi (optional)
                 └───────────────────────────────────────────────┘
```

- **The codec** owns everything where microseconds matter: the ANC mics connect to it, it runs the anti-noise and transparency filters in hardware, and it mixes in the music.
- **The ESP32-S31** owns everything where milliseconds are fine: radios, files, USB, call processing, and the *slow* part of ANC (choosing modes, adapting filters to fit, wind detection). It updates the codec's filter sets over I2C/SPI.

Sony (Bluetooth SoC + QN1/QN3) and Bose (Qualcomm S5 + customised ADI chips) split the work the same way.

### Why the ESP32 can't do ANC by itself

It's not the CPU. It's the time it takes sound to get in and back out. Anti-noise only cancels if it arrives in phase with the noise. A delay τ leaves a residual of about **2π·f·τ**. For about 20 dB of cancellation the highest usable frequency is roughly **f ≈ 0.016 / τ**:

| Total delay τ | About 20 dB of cancellation up to |
|---|---|
| 5 µs (ANC codec, filter bypassed) | ~3.2 kHz |
| 25 µs | ~640 Hz |
| 50 µs | ~320 Hz |
| 1 ms (a well-tuned I2S + DMA path) | ~16 Hz ❌ |

An I2S mic's decimation filter, DMA buffers, RTOS jitter and a DAC's interpolation filter add up to roughly **0.5–2 ms** (estimate). One sample at 48 kHz is already 20.8 µs. ANC codecs avoid this by sampling at 192–768 kHz with very short filters and a hardwired path straight to the amplifier.

(An MCU-only approach *can* cancel steady periodic hum, like engines or fans, because it's predictable. Not voices or traffic.)

### Listening modes

| Mode | Outside mics → drivers | What you hear outside |
|---|---|---|
| **Off** | No | Passive isolation only: muffled, low rumble still there. Lowest power |
| **Transparency** | Yes, same phase, high frequencies restored | Close to wearing nothing |
| **ANC** | Yes, inverted | Much quieter, mostly low frequencies removed |
| **Hearing enhancement** | Yes, frequency-shaped gain + compression | Louder and clearer, tuned to your hearing |

Transparency needs low latency too: a delayed copy mixed with the sound leaking through the cup causes comb filtering (1 ms delay → first notch at 500 Hz, then every 1 kHz). So transparency also lives in the codec's fast path. In practice, modes are just **sets of filters stored in the codec**, and the S31 switches between them.

---

## Key design decisions and trade-offs

### Main SoC: ESP32-S31 (not H4, not nRF5340)

| | **ESP32-S31** ✅ | ESP32-H4 | nRF5340 |
|---|---|---|---|
| Bluetooth Classic (A2DP/HFP) | ✅ | ❌ LE only | ❌ LE only |
| LE Audio | ✅ (binary library, preview) | ✅ (same library) | ✅ open host stack (Zephyr) |
| CPU | 2× RISC-V 320 MHz, SIMD | 2× RISC-V 96 MHz | 2× Cortex-M33 |
| RAM | 512 KB + PSRAM | 384 KB | 512 KB + 64 KB (app + net core) |
| USB | **2.0 High-Speed OTG** (480 Mbps) | OTG (probably Full-Speed) | Full-Speed |
| SD | SDIO 3.0 host, 4-bit | SDIO not confirmed | SPI |
| Availability | ✅ mass production since July 2026, $3.80–5.33 (Mouser) | Samples on request only | ✅ |
| Power draw | Higher (Wi-Fi-class chip) | ✅ Low | ✅ Low |

**Why the S31 wins:** LE-only chips can't stream audio from devices without LE Audio, and that is a big list in December 2026:

| Device | LE Audio status |
|---|---|
| iPhone / iPad | ❌ not supported per nearly all sources |
| Mac | ❌ no general support found |
| Windows 11 | 🟡 since 22H2, *if* radio + drivers + firmware support it |
| Android | 🟡 since Android 13, *if* the phone maker enabled it |
| Cars, TVs, consoles, in-flight adapters | ❌ almost all Classic only |

The S31 falls back to Classic everywhere else. Its extra processing power covers call DSP and hearing processing on top of playback. Its High-Speed USB is not used in rev A: the USB port sits in the other ear cup, so the link runs at Full-Speed. Its higher power draw matters less in an over-ear headphone with a 1100 mAh battery than it would in an earbud.

### ANC codec: candidates

| Chip | Fast-path latency | Pros | Cons |
|---|---|---|---|
| **ADI ADAU1860** | 5 µs @ 768 kHz (12.9 µs @ 192 kHz), filter bypassed | English datasheet, designed for hearables with ANC, ADI already supplies Bose | WLCSP (needs professional assembly), SigmaStudio tool is closed, price not found |
| **ADI ADAU1787** | 5 µs (ADI: "low enough for ANC headphone applications") | 4 ADC / 2 DAC, same family | Same as above |
| **Renesas DA7414 / DA7413 / DA7402** | 5.2 µs fast EQ, 25 µs through DSP | Hybrid digital ANC codecs | Availability and tools to check |
| **JieLi AC7006** | 7.5 µs, 750 kHz ANC engine, 20 biquads per path | **$0.46 on LCSC**, quantity 1 | Closed SDK, mostly Chinese docs. It's a full Bluetooth SoC used as a coprocessor |
| ams AS3435 / AS3415 | Analog, essentially no delay | Feedback / feedforward, built-in unpowered bypass, $3.50–3.90 per chip at 1k | Late in its lifecycle, less flexible |

**Leaning towards ADI or Renesas** for an open design, **if** the fast-path filters can be loaded over I2C with coefficients computed by open tools (e.g. Python) without the vendor's closed GUI. That is the first thing to verify. The AC7006 is the cheap fallback.

Selection criteria still to check: **analog *and* digital (PDM) mic inputs** (so the donor's mic type never forces a redesign), ball pitch vs JLCPCB limits, register documentation, price, quantity-1 availability.

### What the commercial headphones use (for reference)

| Headphone | Bluetooth | ANC | Notes |
|---|---|---|---|
| Sony WH-1000XM6 | MediaTek MT2833A + Sony V2 | **Sony QN3** | #1 at RTINGS (2026) |
| Bose QC Ultra | Qualcomm S5 Gen 2 | **2× ADI chips customised for Bose** | 12 mics |
| Sony WH-1000XM4 | not identified | **Sony QN1** | about 7 mics |
| AirPods Max | Apple H1 (H2 since 2026) | built in | |
| Sony WH-CH730N | **Airoha AB1585M** | built in | budget |

All-in-one chips (Qualcomm QCC5181, Bestechnic BES2700, Airoha AB1585, Realtek RTL8773J) are effectively **out of reach for an open project**: SDKs under NDA, sold to high-volume customers. JieLi parts are the exception, since they're sold one at a time on LCSC.

**Lesson:** the ANC silicon is a commodity (even a $0.46 chip has a µs fast path). ANC *quality* comes from acoustics, mic count/placement, tuning and adaptive algorithms. The first two we inherit from the donor. The last two are this project's work.

---

## Hardware details

| Block | Plan | Notes |
|---|---|---|
| SoC | ESP32-S31 (module if it fits, else bare chip) | A module brings pre-certified radio + antenna. A bare chip means RF layout and certification are on us |
| ANC codec | See candidates above | WLCSP → JLCPCB Standard assembly |
| Mics | Reuse the XM4's FF/FB ANC mics and 3-mic voice array | Type (analog/PDM) TBD at teardown |
| Drivers | Reuse the XM4's | Impedance/sensitivity TBD → amp sizing |
| Touch panel | Optional in rev A: an Azoteq IQS550 I2C trackpad controller on SUB R | The panel's connector and electrode pattern are unknown until teardown. The two buttons on the left cup do everything without it |
| microSD | Socket reachable behind the ear pad, or internal + USB/Wi-Fi access | SDIO 4-bit |
| USB-C | Reuse the XM4's port. **Replacement daughterboard if its data lines aren't wired** | High-Speed USB needs D+/D− routed properly |
| Charger | Single-cell Li-ion with **power path** + NTC | The system runs from USB while the battery charges, so every mode works plugged in. Linear, or well-filtered switching: ANC mics are sensitive to noise |
| Battery | Reuse the XM4's 1100 mAh | |
| Aux jack | Reuse. Small ADC + jack detect. No unpowered bypass in rev A | TRS or TRRS TBD |
| PCB | Probably 4 layers | RF + audio + WLCSP fan-out. Ground loops: separate USB and analog returns |

### Teardown checklist (step 1)

Fill it in on the worksheet: [docs/teardown/sony-wh-1000xm4.md](docs/teardown/sony-wh-1000xm4.md) (template for other donors: [docs/teardown/_template.md](docs/teardown/_template.md)).

1. Ribbon-cable connectors: pitch, pin count, part numbers (do mating parts exist?)
2. Mic types: analog or PDM, and their positions
3. Board count, positions, cavity dimensions (3D scan or calipers)
4. Driver impedance and sensitivity
5. Touch-sensor electrode layout
6. USB-C daughterboard: are D+/D− connected to the main board?
7. Aux jack: TRS or TRRS, switch contacts
8. Free space for SD slot, charger, module
9. Battery connector and protection circuit

---

## Firmware

| Area | Building blocks | Status |
|---|---|---|
| Classic Bluetooth (A2DP, AVRCP, HFP) | ESP-IDF Bluedroid (open host), [`esp_bt_audio`](https://components.espressif.com/components/espressif/esp_bt_audio/examples/bt_audio) (Classic + LE in one API) | Available |
| LE Audio | [`esp-ble-audio-lib`](https://github.com/espressif/esp-ble-audio-lib) (Zephyr-derived, Apache 2.0, **binary**, preview API) | Preview |
| USB composite (UAC2 + CDC + MSC) | [`esp_tinyusb`](https://components.espressif.com/components/espressif/esp_tinyusb/versions/2.3.0/readme?language=en), `esp_device_uac` | Pieces exist, no S31 three-in-one example found |
| SD playback | SDMMC + FATFS/exFAT, MP3/FLAC/Opus decoders | Standard |
| Call DSP | Open (speexdsp, RNNoise…) or Espressif's AFE (closed) | Choice TBD |
| Hearing processing | Port ideas from [openMHA](https://pmc.ncbi.nlm.nih.gov/articles/PMC8900986) / Tympan | Later |
| Config | Web Serial page (Chrome/Edge): EQ, modes, controls, hearing profile, firmware update | To build |

Things the firmware must handle:

- **Source arbitration:** USB vs Bluetooth vs aux vs SD (e.g. last one to start playing wins), with mixing for calls.
- **SD is exclusive:** while the computer has the card mounted, local playback pauses (same as music players).
- **iPhone 17 quirk:** its wideband HFP (mSBC) decoder wants each audio frame [aligned to its own packet](https://developer.apple.com/forums/thread/817800).
- **USB endpoints:** UAC2 + CDC + MSC need about 5 IN endpoints. Check the S31 controller limit.

---

## Hearing enhancement mode

A closed over-ear cup blocks high frequencies well and low ones poorly. Hearing loss is mostly in the highs, which is where the gain goes anyway. So:

- **Highs:** the leak is far below the amplified signal, so a few ms of processing on the S31 is fine. (Leak 10 dB below → about ±2–3 dB ripple. 15 dB below → about ±1.5 dB.)
- **Lows:** pass them through the codec's µs transparency path (no comb filtering), or cancel the leak with feedback ANC.

| | Level 1: "boosted transparency" | Level 2: hearing-aid style |
|---|---|---|
| Runs on | Codec fast path | Lows on the fast path, highs through the S31 |
| Latency | µs | Aim for 3–8 ms. Hearing-aid literature uses ~10 ms as the usual upper limit |
| Processing | Fixed EQ from the user's hearing test, limiter | Multi-band compression, noise reduction, directional focus (voice-mic array), howl control, limiter |

- **Hearing test in the headphone:** every build uses the same driver and cup, so the project measures the level calibration **once** and ships it for everyone (± a few dB unit variation, not a clinical audiogram).
- **Fitting:** public rules (half-gain, NAL-R). NAL-NL2 / DSL v5 may need licences.
- **Compression matters more than gain:** a damaged ear loses soft sounds but still finds loud sounds loud.
- **Safety and regulation:** a hard output limit is mandatory. In the US, OTC hearing aids are capped at 111 dB SPL (117 dB SPL with input-controlled compression), and *claims* decide whether a device is a hearing aid. In the EU, hearing aids are medical devices. **This project makes no medical claims:** it's a "conversation boost" feature.

---

## Manufacturing and distribution

### Goal

Anyone can **download a zip, upload it to JLCPCB, and order** a fully assembled board. For less technical people: **pooled orders** through a webshop or a Crowd Supply-style campaign.

### Pipeline

- **Design:** [KiCad](https://www.kicad.org/), every part carrying its LCSC part number.
- **CI:** [KiBot](https://kibot.readthedocs.io/en/latest/usage_with_ci_cd.html) in GitHub Actions. On every release it builds **one zip per variant** (`openheadphone-xm4-revA-jlcpcb.zip`: Gerbers, BOM, placement), with JLCPCB rotation fixes (`_rot_footprint_jlcpcb`).
- **Firmware:** browser-based flashing over USB-C (check esptool-js / ESP Web Tools support for the S31).
- **Calibration:** shared per-donor calibration file + guided self-test (mics, drivers, SD).

### Variants

- **Assembly variants** (same board, different parts list: fitted/not fitted, alternative mics, SD socket type) → cheap, KiBot variants.
- **Package or donor variants** (new layout) → more work. Routing around a WLCSP audio codec is the delicate part, so stick to **one codec per hardware revision**.
- **Core + adapter split** (if the cavity allows): a shared core board (S31, codec, power, SD) plus a small per-donor adapter (rigid or flex) mating with that donor's ribbons.

### JLCPCB constraints (as of December 2026)

| Issue | Finding | Plan |
|---|---|---|
| ESP32-S31 at JLCPCB/LCSC | Not stocked yet. Forum reports: Mouser stock from November, DigiKey "next year" | Global Sourcing or consigned parts ($0.142/part, untested by JLCPCB) until stocked |
| WLCSP codecs | Standard assembly: BGA down to 0.35 mm (capabilities page says 0.3 mm). Economic: 0.5 mm. Nothing specific on WLCSP | Standard tier, check pitch, ask JLCPCB |
| Setup fees | $3 per distinct extended part (Standard) | Basic parts for all passives, few extended parts, pool orders |

### Selling boards

Selling assembled boards makes the seller the manufacturer: **CE (RED, RoHS, WEEE)** in the EU, **FCC** in the US. A pre-certified radio module makes this far easier. The board reuses the donor's battery, so no lithium shipping.

---

## Cost estimate

**Everything here is an estimate or a December 2026 listing price. Check before ordering.**

### One build (user cost)

| Item | Cost |
|---|---|
| Used Sony WH-1000XM4 | $127–190 (US), from about €124 refurbished (EU). Broken "for parts" units likely cheaper |
| OpenHeadphone board set from JLCPCB, assembled | **about $250 per set when ordering 2, about $87 when ordering 10** (table below) |
| Optional: new pads | about $16 |
| **Total** | **about $230–290 in a group order of 10**, about $390–450 alone, vs about $450 for a new flagship |

### Board set from JLCPCB, fully assembled

See [What a board set costs](#what-a-board-set-costs) near the top of this page.

### Development setup (for contributors)

| Item | Cost |
|---|---|
| Donor XM4 for teardown | about $130–190 |
| ESP32-S31 dev board (CoreBoard / Korvo) | TBD. Older Espressif DevKitCs are about $17–23 |
| ANC codec evaluation board + measurement mic | about $200–400 *(estimate)* |
| Bose QC35 II | already owned (second donor) |

---

## Beyond the XM4: other shells

If it works on the XM4, most of the work carries over. Each new donor only adds a thin, mostly data-only layer, the way **QMK** handles keyboards or **LineageOS** handles phones.

| Shared by every donor | Redone per donor |
|---|---|
| Core electronics (S31, codec, charger, SD, USB) | Board outline and connectors |
| All firmware | ANC filter sets (re-measured, re-tuned) |
| Config page, tools, CI pipeline | Mic positions → beamforming parameters |
| ANC tuning *method* and scripts | Driver calibration |
| Test and calibration procedure | Controls mapping, battery connector |

Repo layout idea, once there is more than one donor (today everything is at the root, see [Repository layout](#repository-layout)):

```
core/                 shared schematic sheets, firmware
donors/sony-xm4/      board outline, adapter, ANC filters, mic map, calibration, controls
donors/bose-qc35ii/   ...
tools/anc-tuning/     measurement + filter-fitting scripts
```

**Donor scoring:** used supply, spare parts (pads/headband/battery), USB-C present, ribbon cables vs soldered wires, internal space, mic count/placement, physical buttons vs touch, closed-back seal, screws vs glue.

**Next candidates:** Bose QC35 II (huge installed base, simple buttons), Sony WH-1000XM3 (same QN1 family, soldered wires), Bose QC45 (USB-C, newer).

**Long term:** an open, printable or moldable **custom shell designed around a popular existing pad fit** (e.g. the XM4's), so pads are always available and nobody needs a donor. The XM4 version de-risks the electronics and firmware first.

---

## How open is "open"?

Honestly: not 100%, and no wireless audio product is today.

| Layer | Openness |
|---|---|
| PCB, schematics, mechanical adapters | ✅ fully open |
| Application firmware, DSP, config tools | ✅ fully open |
| Bluetooth host (Classic) | ✅ open (Bluedroid) |
| LE Audio profiles | 🟡 Zephyr-derived binary library (Apache 2.0) |
| Bluetooth controller / radio | ❌ binary blob (true for every vendor) |
| ANC codec silicon and its configuration tool | ❌ closed silicon. 🟡 Goal: load filters without closed tools |
| Donor shell, drivers, mics | ❌ Sony's, reused |

---

## Risks and open questions

| Risk | Level | Mitigation |
|---|---|---|
| **ANC tuning:** matching Sony's QN1 on the first try is unlikely | 🔴 | Bench test early with an eval board and a real XM4 cup. Make the product worth it even with "good, not Sony-level" ANC. AC7006 fallback |
| **Fit inside the XM4:** connectors, cavity, module size | 🔴 | Teardown first, before any PCB spend |
| LE Audio library is binary and in preview | 🟡 | Classic works regardless. Track Espressif releases |
| Three-function USB composite on the S31 not demonstrated | 🟡 | Start from S3 examples. Check endpoint limits |
| Battery life on a Wi-Fi-class SoC | 🟡 | Measure. Wi-Fi off by default. 1000 mAh helps |
| S31 not stocked at JLCPCB | 🟡 | Global Sourcing / consignment until it is |
| ANC filters need closed vendor tools | 🟡 | Verify register-level loading before picking the codec |
| Certification for sold boards | 🟡 | Pre-certified module |
| XM4 donor supply shrinks over time | 🟢 | Large used market. Multi-donor plan. Custom shell long term |

---

## Roadmap

1. **Teardown** a used XM4 (≈ $150): fill in the checklist above. *Answers the fit question.*
2. **Codec shortlist:** ADAU1860 vs ADAU1787 vs DA7414 vs AC7006 on mic inputs, package, price, register docs, tool openness, quantity-1 availability.
3. **ANC bench test** (≈ $200–400): codec eval board + S31 dev board + real XM4 cup + measurement mic. *Answers the ANC question.*
4. **Repo skeleton:** KiCad project, `core/` + `donors/`, KiBot config with JLCPCB outputs and variants, GitHub Actions.
5. **PCB rev A** (v0.1 features), firmware bring-up, browser config page.
6. **v0.2:** tuned hybrid ANC, good call DSP.
7. **v0.3:** hearing enhancement, polished LE Audio, companion dongle, second donor.

---

## Prior art and references

**Open hardware and projects**
- [OpenEarable](https://open-earable.teco.edu/) · [GitHub](https://github.com/OpenEarable/open-earable): open earbuds with LE Audio, SD, mics
- [PineBuds Pro](https://pine64.org/documentation/PineBuds_Pro/): ANC earbuds with partly open firmware
- [Ploopy Headphones](https://ploopy.co/headphones): open wired headphones
- [Homebrew Headphones](https://homebrewheadphones.com/): 3D-printed Bluetooth headphones
- [open-anc-headphones](https://github.com/ElryanTheExplorer/open-anc-headphones): ANC experiment in an XM4 shell
- [MiciMike drop-in PCB](https://www.cnx-software.com/2026/04/29/micimikes-open-source-drop-in-pcb-converts-google-home-mini-into-a-local-voice-assistant/): open replacement-board precedent
- [openMHA](https://pmc.ncbi.nlm.nih.gov/articles/PMC8900986), [Tympan](https://publish.illinois.edu/corey1/tympan-asa/), [UCSD Open Speech Platform](https://cseweb.ucsd.edu/~dehong/pdf/osp.pdf): open hearing-aid research

**Donor documentation**
- [52Audio XM4 teardown (Walkman Blog)](https://thewalkmanblog.blogspot.com/2020/08/sony-wh-1000xm4-teardown-by-52audio.html)
- [XM4 service manual](https://www.scribd.com/document/657493665/WH-1000XM4-Service-Manual) · [exploded diagram](https://cdn.needapart.co.nz/manuals/WH-1000XM4_Consumer_Diagram.pdf)
- [iFixit XM4 touch sensor](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Touch+Sensor+Replacement/167571) · [battery](https://www.ifixit.com/Guide/Sony+WH-1000XM4+Battery+Replacement/143625) · [parts](https://www.ifixit.com/Parts/Sony_WH-1000XM4)
- [iFixit QC35 teardown](https://www.ifixit.com/Teardown/Bose+QuietComfort+35+PARTIAL+Teardown/114932) · [QC35 pinout gist](https://gist.github.com/foriequal0/edc3d7c6183d183331fa464dfc497ed7)

**Chips**
- [ESP32-S31 datasheet (pre-release)](https://documentation.espressif.com/esp32-s31_datasheet_en.pdf) · [mass production news](https://www.espressif.com/en/news/ESP32_S31_Mass_Production) · [ESP-IDF LE Audio (S31)](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s31/api-reference/bluetooth/esp-ble-audio.html) · [S31 USB device stack](https://docs.espressif.com/projects/esp-usb/en/latest/esp32s31/usb_device.html)
- [ESP32-H4](https://www.espressif.com/en/products/socs/esp32-h4)
- [ADAU1860](https://www.analog.com/media/en/technical-documentation/data-sheets/adau1860.pdf) · [ADAU1787](https://www.analog.com/media/en/technical-documentation/data-sheets/adau1787.pdf) · [Renesas DA7414](https://www.renesas.com/en/products/da7414) · [JieLi AC7006 (LCSC)](https://lcsc.com/product-detail/Digital-Signal-Processors-DSP-DSC_JieLi-Tech-AC7006F8_C19946121.html) · [ams AS3435](https://ams-osram.com/products/sensors/active-noise-cancellation/ams-as3435-active-noise-cancellation)
- [Bose QC Ultra teardown (Qucox)](https://www.qucox.com/bose-quietcomfort-ultra-teardown/) · [XM6 FCC parts (iPhone Mania)](https://iphone-mania.jp/goods-595423/) · [BES2700 NDA note (CNX)](https://www.cnx-software.com/2025/06/02/bestechnic-bes2700yp-arm-cortex-m55-bluetooth-audio-soc-targets-headphones-earbuds-portable-speakers/)

**Stock behaviour of the donors and flagships**
- [Sony WH-1000XM4 Help Guide: can't be turned on while charging](https://helpguide.sony.net/mdr/wh1000xm4/v1/en/contents/TP0002752841.html)
- [Bose QC Ultra 2nd gen: Bluetooth disabled while charging](https://www.bose.co.uk/en_gb/support/articles/HC2482/productCodes/QCUH2-HEADPHONEARN/article.html) · [Engadget review (USB-C lossless while charging)](https://www.engadget.com/audio/headphones/bose-quietcomfort-ultra-headphones-2nd-gen-review-impactful-upgrades-to-a-familiar-formula-150000709.html)

**Bluetooth and calls**
- [Windows 11 LE Audio stereo + mic](https://support.microsoft.com/en-us/Windows/Hardware/Bluetooth/configuring-bluetooth-le-audio-quality-settings-on-windows-11)
- [iPhone Bluetooth codecs](https://lab.blafili.com/compatibility/iphone)
- [Android super-wideband speech (HFP 1.9)](https://mobilesyrup.com/2023/04/17/android-bluetooth-calls-improved-super-wideband-speech/)

**ANC and hearing**
- [FPGA feedforward ANC paper](https://www.mdpi.com/2076-3417/12/11/5300/pdf) · [Hearing aid delay effects](https://hesp.umd.edu/sites/hesp.umd.edu/files/pubs/Hearing%20Aid%20Delay%20Effects.pdf) · [FDA OTC hearing aid rule](https://pubs.asha.org/doi/full/10.1044/2022_PERSP-22-00058)

**Manufacturing**
- [JLCPCB assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) · [assembly pricing](https://api.jlcpcb.com/help/article/pcb-assembly-price) · [consignment terms](https://jlcpcb.com/help/article/consignment-part-terms-conditions)
- [KiBot CI/CD](https://kibot.readthedocs.io/en/latest/usage_with_ci_cd.html) · [ESP32-S31 at JLCPCB (EEVblog thread)](https://www.eevblog.com/forum/manufacture/esp32-s31-wroom-and-jlcpcb/)

---

## Contributing

Very early days, so the most useful contributions right now are:

- **Teardown data** for the XM4 (photos, measurements, connector part numbers, mic types).
- **Corrections** to anything above: wrong numbers, missed projects, newer chips.
- **ANC / acoustics experience:** measurement rigs, filter design, tuning workflows.
- **Codec experience:** especially loading fast-path filters on ADI/Renesas parts without closed tools.

Open an issue or a discussion. In the VibePCB spirit, AI-assisted contributions are welcome, as long as a human has checked them against reality.

---

## License and trademarks

Licensed per folder. Details and the copyright notice are in [NOTICE](NOTICE):

| What | License | In short |
|---|---|---|
| Hardware: KiCad project files, `exports/` | [CERN-OHL-S-2.0](LICENSE) (strongly reciprocal) | Anyone may make, modify and sell boards. If you ship boards from a **modified** design, you must publish the modified design. Keep the source URL on the board |
| `lib/`: symbols, footprints, 3D models | [CC BY-SA 4.0 + KiCad exception](lib/README.md) | Use the parts in any design, with no obligations. Some files are derived from KiCad's library, which requires this license |
| `scripts/`, CI, firmware (later) | [MPL-2.0](LICENSES/MPL-2.0.txt) | Changes to these files stay open. Linking Espressif's closed Bluetooth libraries is fine |
| `docs/`, this README | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) | Share and adapt with attribution, same license |
| `datasheets/` | Their manufacturers' | Mirrored for convenience |

The ESP32 module, the ANC codec and other bought parts count as "Available Components" under CERN-OHL-S: their internals don't have to be open.

**Trademarks:** this project is **not affiliated with, endorsed by, or sponsored by Sony, Bose or any other manufacturer.** Product names are used only to describe compatibility ("compatible with WH-1000XM4"). Opening your headphones voids any remaining warranty. You do it at your own risk.
