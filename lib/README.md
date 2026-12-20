# Project library: `openheadphone_jlc`

Symbols, footprints and 3D models used by the board. They are loaded through the project's `sym-lib-table` / `fp-lib-table` as `${KIPRJMOD}/lib/...`, and the models are kept in the repo so CI can render them.

## License

Everything in `lib/` is licensed under [CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt), **with the same exception as the KiCad libraries**:

> To the extent that the creation of electronic designs that use 'Licensed Material' can be considered to be 'Adapted Material', then the copyright holder waives article 3 of the license with respect to these designs and any generated files which use data provided as part of the 'Licensed Material'.

In short: use these parts in any design, open or closed, with no obligations for that design. If you redistribute the library itself (modified or not), keep it under CC BY-SA 4.0 and keep the attributions below.

Files derived from KiCad must stay CC BY-SA 4.0 anyway, so the whole folder uses that license, to keep things simple.

## Provenance

| File | Origin | Changes |
|---|---|---|
| `openheadphone_jlc.pretty/ESP32-S31-WROOM-1.kicad_mod` | KiCad library `RF_Module:ESP32-S3-WROOM-1` (KiCad 10.0), by the [KiCad Libraries Team](https://www.kicad.org/libraries/license/), CC BY-SA 4.0 with the exception above | 2026-12: renamed; description, tags, datasheet link and 3D model path changed; 20 inner pads (42–61) added from the ESP32-S31-WROOM-1 datasheet v0.5 land pattern. See [docs/parts/esp32-s31-wroom-1.md](../docs/parts/esp32-s31-wroom-1.md) |
| `openheadphone_jlc.3dshapes/ESP32-S3-WROOM-1.step` | KiCad 3D library `RF_Module.3dshapes/ESP32-S3-WROOM-1.step` (KiCad 10.0), KiCad Libraries Team, CC BY-SA 4.0 with the exception above | None. Stand-in for the S31 module (same outline) |
| `openheadphone_jlc.kicad_sym`, symbol `ESP32-S31-WROOM-1` | Written for this project from the ESP32-S31-WROOM-1 datasheet v0.5 pin table | — |
