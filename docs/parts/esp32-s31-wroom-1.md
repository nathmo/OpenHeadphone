# ESP32-S31-WROOM-1: symbol and footprint

KiCad 10 ships no ESP32-S31 parts, so the project library [`lib/openheadphone_jlc`](../../lib/) has its own.

- Datasheet: [esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf](../../datasheets/esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf), **v0.5, preliminary** (73 pages).
- Module: 18.0 × 25.5 × 3.1 mm, 61 pads, PCB antenna (WROOM-1) or U.FL (WROOM-1U).
- LCSC: none yet. The BOM shows an empty LCSC field and `jlc_package.py` warns about it.

## Footprint: `openheadphone_jlc:ESP32-S31-WROOM-1`

The S31 module keeps the ESP32-S3-WROOM-1 outline and adds 20 pads under the module. So the footprint is KiCad's `RF_Module:ESP32-S3-WROOM-1` plus pads 42–61:

| Pads | Where | Size (mm) | Position (mm, module centre = 0,0, Y down) |
|---|---|---|---|
| 1–40 | Edge, same as S3 | 1.5 × 0.9 | Unchanged from KiCad's S3 footprint |
| 41 | Thermal pad (GND) + 12 vias, same as S3 | 3.9 × 3.9 | Centre (−1.5, 2.46) |
| 42–49 | Row above the thermal pad, 42 on the right | 0.4 × 0.8 | Y = −0.14, X = 1.3 − (n − 42) × 0.8 |
| 50–55 | Column left of the thermal pad, top to bottom | 0.8 × 0.4 | X = −4.1, Y = 0.86 … 4.86, 0.8 pitch |
| 56–61 | Column right of the thermal pad, **61 at the top** | 0.8 × 0.4 | X = 1.1, Y = 4.86 (56) … 0.86 (61) |

The inner-pad geometry was measured from the vector drawing of the recommended land pattern in the datasheet (PDF → SVG → pad rectangles in mm). The edge pads, thermal pad and vias from the same drawing land exactly on KiCad's S3 footprint, which confirms the scale and origin.

Gaps: inner pads sit about 0.25 mm from the thermal pad copper, which is fine for JLCPCB (0.1 mm minimum).

**3D model:** `lib/openheadphone_jlc.3dshapes/ESP32-S3-WROOM-1.step` is the **S3** model, used as a stand-in. Same outline, but 3.2 mm high instead of 3.1 mm, and it doesn't show the inner pads. Replace it if Espressif publishes an S31 model.

### Check before ordering boards

- [ ] Compare against the **final** (non-preliminary) datasheet. Land patterns sometimes change between v0.x and v1.0.
- [ ] Print the F.Cu layer 1:1 and lay a real module on it.
- [ ] Inner pads are hidden under the module: they can only be inspected by X-ray. Ask JLC for X-ray inspection, or keep critical signals off pads 42–61 on the first prototype.

## Symbol: `openheadphone_jlc:ESP32-S31-WROOM-1`

One unit, 61 pins. Power at the top/bottom, EN/USB/UART/IO0–IO19 on the left, IO20–IO61 on the right. GND pads 40 and 41 are hidden pins stacked on pad 1.

| Pad | Name | Pad | Name | Pad | Name | Pad | Name |
|---|---|---|---|---|---|---|---|
| 1 | GND | 17 | IO22 | 33 | IO47 | 49 | IO15 |
| 2 | 3V3 | 18 | IO23 | 34 | IO54/MTDO | 50 | IO16 |
| 3 | EN | 19 | IO24 | 35 | IO55/MTCK | 51 | IO17 |
| 4 | IO2 | 20 | IO25 | 36 | RXD0 | 52 | IO18 |
| 5 | IO3 | 21 | IO36 | 37 | TXD0 | 53 | IO19 |
| 6 | IO4 | 22 | IO37 | 38 | IO56/MTDI | 54 | USB_D− |
| 7 | IO5 | 23 | IO38 | 39 | IO57/MTMS | 55 | USB_D+ |
| 8 | IO0 | 24 | IO39 | 40 | GND | 56 | IO48 |
| 9 | IO1 | 25 | IO40 | 41 | GND (thermal) | 57 | IO49 |
| 10 | IO6 | 26 | IO60 | 42 | IO8 | 58 | IO50 |
| 11 | IO7 | 27 | IO61 | 43 | IO9 | 59 | IO51 |
| 12 | IO35 | 28 | IO42 | 44 | IO10 | 60 | IO52 |
| 13 | IO33 | 29 | IO43 | 45 | IO11 | 61 | IO53 |
| 14 | IO34 | 30 | IO44 | 46 | IO12 | | |
| 15 | IO20 | 31 | IO45 | 47 | IO13 | | |
| 16 | IO21 | 32 | IO46 | 48 | IO14 | | |

Notes from the datasheet (v0.5, tables 3-1 and 4-1 to 4-3):
- **microSD:** the SDIO host is on IO20–IO25 (pads 15–20): DATA0 = IO20, DATA1 = IO21, DATA2 = IO22, DATA3 = IO23, CLK = IO24, CMD = IO25.
- **USB:** USB_D+/D− (pads 55/54) are the **High-Speed** USB 2.0 OTG pins. Route them as a 90 Ω differential pair. IO33/IO34 (pads 13/14) carry a second, full-speed USB PHY.
- **Strapping pins:** GPIO36 and GPIO37 (floating by default), GPIO60 and GPIO61 (weak pull-up). **GPIO61 low at reset = download mode** (USB or UART), so the BOOT button goes on IO61 (pad 27). IO36 (pad 21) has a footnote in the pin table: check its pull-up before reusing it.
- **32 kHz crystal:** IO0/IO1 (pads 8/9) are XTAL_32K_N/P if a low-power clock crystal is fitted.
- **Touch:** TOUCH_CH0–13 are on IO6, IO7 and IO8–IO19, which is useful for the donor's touch panel.
- **UART0:** RXD0 = GPIO59, TXD0 = GPIO58.
