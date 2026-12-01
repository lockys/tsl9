# TSL9 reverse engineering

[繁體中文](README.md) · [简体中文](readme.zh-CN.md)

**TSL9 = 非凡司令官**.

Rebuild Feifan TSL9 firmware in C/C++ and study Bluetooth OTA and compatibility with the original hardware.

[`legacy-options-2026-10-20`](firmware-downloads/legacy-options-2026-10-20/) contains firmware captured from the official update service.

**Disclaimer: This project uses Codex vibe coding with REA for experimental reconstruction. Reverse engineering has not yet produced verified, working TSL9 firmware. Rebuilt BINs have not passed full validation on the original hardware; successful OTA readback does not prove working features.**

**Verified reconstruction byte coverage: 95.75%** (73,538/76,800 bytes; code 69,412B + data 4,126B). Counts only C/C++ reconstruction that passes byte-for-byte comparison at original addresses; this is not feature completion or flash readiness. [Evidence](experiments/tsl9-event-word-table-integration/summary.json)

Latest integration: [28B event word DATA added to SRC and original-address verification](experiments/tsl9-event-word-table-integration/readme.en.md);physical execution and compatibility remain unproved.

**Zero-opaque source build**: [`scripts/build-v4160-zero-opaque.py`](scripts/build-v4160-zero-opaque.py) assembles the whole image purely from source (sealed source spans + the 85 compiled `.inc` fragments for the 0x14056 span) with **no opaque payload**; both C and C++ reproduce the v4.1.60 BIN byte-for-byte (sha256 `0ee64183…`), verified against the real decoded BIN. The 0x14056 span also has an independent single-file assembly cross-check. [Notes and repro](experiments/v4160-14056-span-asm-byte-identical/README.md) · [Output images](artifacts/offline-images/ID2966-V4.1.60-zero-opaque-source/). Offline byte-fidelity only; not flash-validated.

Artifact gate:[APP/BIN readiness](experiments/tsl9-event-word-table-integration/readme.en.md):currently not ready. · [Third lookup contract](experiments/tsl9-third-provider-lookup-contract/readme.en.md)

ROM candidates: [C/C++](experiments/tsl9-resident-controller-callback-targets/readme.en.md) · [Sequence DATA](experiments/tsl9-sequence-pattern-data/readme.en.md) · [Trap contract](experiments/tsl9-trap-profile-contract/readme.en.md) · [RAM layout contract](experiments/tsl9-resident-task-layout-contract/readme.en.md);installed compatibility remains unproved.

## Getting started

Requires Python 3.10+ and C11/C++17 compilers. Run the offline model tests from the repository root:

```sh
python3 scripts/portable_verify.py --model runtime-loop --language both
```

On Windows, use `py -3` instead of `python3`. No hardware is connected or flashed.

[Source](src/) · [Build experiments](experiments/) · [Analysis](analysis/) · [Official BINs](firmware-downloads/) · [APK / experimental images](artifacts/)
