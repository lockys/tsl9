# Reachable original code: bounded native component

This component preserves four source intervals from ID2966 V4.1.60: `10CE0..10D2E` (78 B), `11266..11356` (240 B), `114E2..11544` (98 B), and `11544..119C8` (1156 B). The pinned gap-code proposal proves their 518 instruction boundaries and required direct dependencies. No instruction is executed here.

The C11/C++17 assembly source emits 1572 code bytes and one private 2-byte observed source view at `1AB44..1AB46` (`F1 FF`). Four private section-backed `NOTYPE,size=0` entry labels identify captured code addresses; they do not assert original C function extents or ABI. The separate global `OBJECT,size=2` labels newly reconstructed storage, rather than an original C object. Its local LHU use remains conditional on live `GP+36` retaining the initializer pointer. Resident mutation, aliases and IRQ ordering remain unknown.

The 160 semantic relocations comprise 88 direct controls and 36 owned HI/LOW pairs. Fourteen standalone undefined symbols refer to actual existing baseline providers. The two references to `110F8` use the existing section-backed `__tsl9v4160_gatt_code_11252` anchor with addend `-346`; no replacement storage or alias is added. Only relocation immediate bits are cleared, and each section records its original-byte and pre-relocation hashes.

The 17-word table at `1A548..1A58C` remains in the existing 191-byte observed RO carrier at offset 1. The new code refers to that real carrier plus 1. Neither table bytes nor table relocations are emitted again. Its existing raw relative words require the fixed original VA layout; this evidence does not establish general relocatability.

`build/25d36fde29d446ccb203dd434a81c800/verification.json` records successful LLVM 18 C11/C++17 compile-only audits. Both actual RV32 ET_REL objects are byte-identical, contain exactly five allocated sections and 160 relocations, and pass ten actual ELF counterexamples per language through the same inspector. Those counterexamples cover ABS substitution, type/size changes, extra global alias, flags, code/data mutation, relocation omission/type change, and loss of the negative addend. This is a standalone component audit; a full baseline link is not performed here.

The original 23 canonical obligations are not defined by this source. Unknown resident calls, callbacks and pointer lifetimes remain open. The earlier two 12-byte registration windows are excluded. No target execution, emulation, network, hardware, BIN generation or OTA readiness is claimed.

From the workspace root, with the existing Python runtime:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-reachable-data-2026-10-21/native/generate-native.py --check
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-reachable-data-2026-10-21/native/audit-native.py --check apk-analysis/tsl9-v4160-reachable-data-2026-10-21/native/build/25d36fde29d446ccb203dd434a81c800/verification.json
```

Both commands replay read-only source/proof/actual-ELF checks. `final-audit.json` pins every retained file in this directory other than itself. Upstream proof paths and the baseline ELF inspector are hash-bound by the source audit; their existing workspace paths are required for replay.
