# Genuine C/C++ component after call-declaration repair

[繁體中文](README.md) | [English](readme.en.md)

The new call-contract profile's actual C11/C++17 objects are linked with pinned ld.lld into eight genuine C definitions. The profile adds the missing quarter unlock/erase A1 clobbers. Algorithms, complete machine bytes, function extents and all ten relocations remain identical to the prior profile. Two unused genuine functions are retained without GC, relaxation, stubs, opcode carriers or fabricated ABS providers.

Each ET_EXEC contains394 code bytes and eight global FUNCs. Five JAL and five CALL_PLT calls resolve to real C definitions, with no UND, remaining RELA or ABS providers. One RX LOAD covers exactly `.text`; a non-LOAD RISC-V attributes header is metadata. C/C++ code SHA256 is `bc6c4438642ee15072836bb30b7e97fdff168b1c49bda5fe9ce9fdde58283aca`.

Alongside the builder's readback, the unchanged separately implemented ELF reader and prior independent-review core inspect the actual new objects/ELFs: complete function extents, ten call targets,260 immediate bits, preservation of other bytes and seven malformed real-ELF controls. This reuses existing independent checking code; it does not claim a newly assigned independent component reviewer this round.

**No firmware BIN is produced.** VMA0 and entry offset322 describe only an offline component layout, not installed memory ownership or available Flash. Repairing compiler-call declarations does not remove write-frame/timer-output/fault/IRQ/full-original-ABI differences or prove installed BOOT/ROM/BLE OTA. No native/MMIO/CPU/ISA/ESIL/hardware execution occurred.

```sh
python -B check.py --project-root /absolute/project/root
python -B probe.py --project-root ROOT --native-folder NEW_NATIVE --tool-dir LLVM --build-root NEW_CASE_BUILD
python -B check.py --project-root ROOT --component-receipt EXISTING_BUILD/verification.json
```

Default checks sealed metadata only. Actual linking requires a new build directory owned by this case. Explicit receipt mode rereads existing artifacts without relinking or producing a BIN.
