# Historical official SDK reference carrier

This is a separate **REFERENCE-CANDIDATE-ONLY** extraction of the already retained historical public SDK file. It does not replace or modify `../carrier/`, define a native provider, identify the TSL9 resident, or prove a ROM ABI/hardware behavior.

Source: [official fixed-commit wchble_rom.hex](https://raw.githubusercontent.com/openwch/ch32v20x/ec059e0b18046b111ee850e44f105fcd095e775c/EVT/EXAM/BLE/LIB/wchble_rom.hex), commit `ec059e0b18046b111ee850e44f105fcd095e775c`. Retained source `../original-dec2023/wchble_rom.hex`: 526184 bytes, SHA-256 `11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5`, Git blob SHA-1 `13202d1678c9766117d787d98b4de55ed61fc571`. The complete `../original-dec2023/download.json` is hash-bound in the ledger; no download was performed by this extraction.

The local `intel_hex.py` is a byte-identical copy of the already sealed parser: SHA-256 `727ec4a519e751f72180381ab9129d58e351affd0bc467a99889f1f14e77e5df`. Its original seal SHA is `3dae961aea12463a0bf222cabc834572fda131f17ad1b5b752ce075adad43775`. Replay uses the local copy and historical source/provenance, so it does not require reading or changing the earlier extraction.

All 11973 records pass strict syntax, length, checksum, address-mode, EOF and overlap validation: 11968 type-00 data records, three type-02 base records, one type-03 start record, and one final type-01 EOF. Explicit type-02 data bases are `0x40000`, `0x50000`, and `0x60000`. Type-03 `CS=0x4000, IP=0` declares entry `0x40000`; it is separate from each record's address calculation.

There are 191244 actual source bytes in 17 continuous segments. The bounding interval `[0x40000,0x6EB2C)` contains 32 absent bytes. No padding, FF fill, or single flat span was generated.

| Actual interval (end exclusive) | Bytes | Output |
| --- | ---: | --- |
| `[0x40000,0x6EA66)` | 191078 | `REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin` |
| `[s,s+2)`, `s=0x6EA68+4*k`, `k=0..14` | 15 x 2 | One BIN for each actual interval |
| `[0x6EAA4,0x6EB2C)` | 136 | `REFERENCE-CANDIDATE-ONLY-0006EAA4-0006EB2C.bin` |

The 16 holes are `[h,h+2)`, `h=0x6EA66+4*k`, `k=0..15`. The main segment SHA-256 is `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`. `source-map.json` records every segment's exact path, hash, size and contributing record lines; all records retain original source offsets, lengths, checksums, active bases and applicable absolute intervals/data hashes.

Observed source bytes at `0x40034` encode LE32 `0x0006E6A0`. This address contains `CH32V20x_BLE_LIB_V1.31` and its terminating NUL (23 bytes total), not V1.30. At `0x4003C`, LE32 is `0x20000442`. Raw bounded views at `0x40000`, `0x40008` and `0x40034` are preserved in the ledger. These bytes alone do not establish slot calling conventions, low-RAM initialization, compatibility with the application gate or the actual resident installed on a device.

The unchanged parser supports 00/01/02/03/04/05 and rejects unknown types, checksum/count errors, malformed or duplicate start records, inconsistent start declarations, missing EOF, records after EOF, every overlap including identical repeated values, and offset-boundary straddling. Its nine positive and 25 rejection cases are rerun during generation and replay. No target instruction is executed.

Read-only byte-exact replay from the workspace root:

```powershell
python -B apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023/inspect.py --check
```

The absolute script path also works from another working directory. `--check` verifies the input identities, rederives all candidate segments and the ledger, compares their exact bytes, and checks all sealed member hashes without writes. `--write` is a create-only option and refuses a sealed directory. No network operation, installation, D/native modification, provider generation, hardware operation or RISC-V execution is included.
