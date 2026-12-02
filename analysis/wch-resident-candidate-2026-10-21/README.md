# Resident reference investigation and conditional C/C++ port

The missing resident entry at `0x40000` now has two **public SDK reference
candidates** with strict source provenance. Neither measures the resident
actually installed in TSL9. No candidate was linked into the native application
or made into an OTA package.

| Evidence | Confirmed observation | Limit |
| --- | --- | --- |
| `carrier/` | Fixed SDK commit `baef0054588f4826548429ff4e7a9257d752ef2f` contains actual V1.40; 191744 captured bytes in 17 segments | Sparse HEX, not a continuous image |
| `carrier-dec2023/` | Commit `ec059e0b18046b111ee850e44f105fcd095e775c` contains actual V1.31; 191244 captured bytes in 17 segments | Header label V1.30 and `VER_FILE` V1.3 do not replace the embedded marker |
| `app-version-contract/` | Original app `0x199E2` calls the pointer in `0x4003C`, comparing 21 bytes from pointer `0x40034` to app literal `0x1AB1C` | An expected-version operand does not measure actual ROM |
| `historical-version-contract/` | V1.31 matches those 21 bytes; V1.40 differs inside the compared prefix | Full NUL-terminated V1.31 and V1.3 strings differ; gate match alone is insufficient |
| `resident-entry/` | Candidate startup initializes low RAM and ends in MRET; distinct source mappings produce identical 72B comparator code | Actual RAM/IRQ/coherence/MEPC and installed resident identity remain unverified |
| `instruction-reference/` | Official LLVM definitions and vectors decode `0x2294` as `qk.c.lbu a3,0(a3)` under Xwchc | Selecting a decoder profile does not prove the physical CPU profile |
| `memcmp-port-review/` | Independent review of the conditional C/C++ semantic port and actual host/cross-compile artifacts | Host semantics and compile results are not target execution |

The reference comparator reads `0x4002420C`, writes zero there, executes
`FENCE.I`, then compares bytes and restores the saved word on each normal
return. Null arguments and zero length still perform the MMIO operations and
return Boolean 1. These details are preserved in
`experiments/tsl9-wch-memcmp-contract/` in the reconstruction project. Unknown
backend effects/profile and the host observation budget cannot fabricate a
return or restoration.

One startup edge is explicitly unresolved: the inclusive word-copy helper can
read four source bytes beyond the captured V1.40 HEX tail. The following zero
helper overwrites the corresponding destination, but that does not prove the
preceding physical read succeeds. The parser did not insert those missing
bytes. See the bounded entry proof for exact intervals and ordering.

Source acquisition used only the official public WCH SDK and LLVM repositories;
there were no iffrc API calls, target-data uploads, tool installation, firmware
execution/emulation or hardware access in this investigation.

Next requirements remain:

1. Establish the installed resident identity and physical instruction profile.
2. Prove the complete resident bootstrap, RAM availability/visibility, retained
   MEPC, interrupt convention and callback lifetime against that target.
3. Close the original native application's 31 canonical unresolved contracts
   using evidence for their actual role, without fake ABS symbols or filler.
4. Prove the original boot/update layout and Bluetooth OTA acceptance/recovery
   behavior before claiming any rebuilt BIN can be flashed.

The goal remains active. `destination-verification.json`, when present, records
the guarded local delivery and fresh destination model checks. No automatic
GitHub or Google Drive publication is part of this round.
