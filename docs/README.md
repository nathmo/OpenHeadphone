# Docs

Design notes that are too detailed for the main [README](../README.md).

| Folder / file | What's in it |
|---|---|
| [parts/esp32-s31-wroom-1.md](parts/esp32-s31-wroom-1.md) | How the ESP32-S31-WROOM-1 symbol and footprint were made, pin map, what to check before ordering |
| [decisions.md](decisions.md) | Every trade-off made in rev A, with pros, cons and what is still assumed. Read this first |
| [layout/main-l-layout.md](layout/main-l-layout.md) | MAIN L board: outline from photos, stack-up, placement study, what fits and what does not |
| [teardown/](teardown/) | One worksheet per donor headphone: connectors, mics, drivers, cavity dimensions, photos |
| [teardown/sony-wh-1000xm4.md](teardown/sony-wh-1000xm4.md) | First donor |
| [teardown/_template.md](teardown/_template.md) | Copy this for a new donor |

Datasheets live in [../datasheets/](../datasheets/), listed in [INDEX.csv](../datasheets/INDEX.csv) (`file,value,lcsc,references`).

Photos and scans: put them next to the worksheet, in `teardown/<donor>/` (e.g. `teardown/sony-wh-1000xm4/main-board-top.jpg`). Keep each image under about 1 MB.

License: the docs are [CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt). See [NOTICE](../NOTICE) for the rest of the repository.
