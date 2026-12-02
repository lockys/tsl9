# Official SDK resident reference carrier

This directory contains decoded **REFERENCE-CANDIDATE-ONLY** data from the official public SDK Intel HEX at fixed commit `baef0054588f4826548429ff4e7a9257d752ef2f`. It does not identify the resident installed on the analyzed TSL9 device, prove an ABI, provide hardware evidence, or change any native provider.

Source: [official fixed-commit wchble_rom.hex](https://raw.githubusercontent.com/openwch/ch32v20x/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/BLE/LIB/wchble_rom.hex). Original file: `../original/wchble_rom.hex`, 527568 bytes, SHA-256 `5a4331c80f71dda3fc28e13481e185bda6877d8be7977cbfa0238c2f0baadf23`; Git blob SHA-1 `0b484ccaf6466ab984190ffea14448f1d5443054`. `source-map.json` pins the original public-download provenance file as well.

All 12005 records pass syntax, byte-count and modulo-256 checksum validation. The actual file contains 12000 data records, three type-02 address records, one type-03 start record and one final EOF. The three explicit segment-address bases are `0x40000`, `0x50000`, `0x60000`, contributing 65536, 65536 and 60672 source bytes. The type-03 `CS=0x4000, IP=0` start address is `0x40000`; data addresses are derived from each data record's active type-02 base and offset, rather than from file length or the start record.

There are 191744 actual bytes in 17 contiguous segments. Their bounding interval `[0x40000,0x6ED20)` includes 32 absent bytes and must not be treated as a single continuous image. No bytes were inserted, and no filled image is emitted.

| Actual data interval (end exclusive) | Bytes | Output |
| --- | ---: | --- |
| `[0x40000,0x6EC56)` | 191574 | `REFERENCE-CANDIDATE-ONLY-00040000-0006EC56.bin` |
| `[s,s+2)`, `s=0x6EC58+4*k`, `k=0..14` | 15 x 2 | One independently named BIN for each interval |
| `[0x6EC94,0x6ED20)` | 140 | `REFERENCE-CANDIDATE-ONLY-0006EC94-0006ED20.bin` |

The absent intervals are `[h,h+2)`, `h=0x6EC56+4*k`, `k=0..15`. Every segment path, SHA-256, size and contributing original record line is recorded separately. Every record has its source byte offset, ASCII length, line-ending width, checksum, active base and absolute interval/data hash where applicable. Thus the ledger can identify the precise original carrier bytes without conflating the short tail segments with surrounding holes.

Bounded source-byte observations:

- `0x40000`, 16 bytes: `6fe0e206000000000018011800280128`.
- `0x40008`, 16 bytes: `00180118002801280228032800290129`.
- `0x40034`, LE32: `0x0006E890`; that source address contains NUL-terminated `CH32V20x_BLE_LIB_V1.40` (23 bytes including NUL).
- The next eight words beginning at `0x40034` are retained as a raw view in the ledger. For example, `0x4003C` holds `0x20000442`. A low-RAM-valued word is an observed value; its initialization, eventual callable behavior and compatibility with the TSL9 runtime remain separate questions. No slot is treated as invalid merely because it is outside the flash segments.

`intel_hex.py` supports record types 00/01/02/03/04/05, with a standard initial address base of zero. It rejects unknown types, malformed metadata/start records, inconsistent type-03/type-05 entry declarations, duplicate start declarations of the same type, records after EOF, missing EOF, any overlapping byte (including an identical repeated value), invalid syntax/checksum/count, and a data record straddling its 16-bit offset boundary. Type-03 and type-05 may coexist only if they denote the same entry; this is an explicit strict policy. The source, record-count and decoded-data budgets are bounded. Nine positive host parser cases and 25 rejection cases cover all six supported types, address-mode replacement, holes, out-of-order nonoverlapping data, the final uint32 address, CRLF and malformed inputs. These are parser checks, not target execution.

Reproduce all candidate BINs and the ledger byte-for-byte, read-only, from the workspace root:

```powershell
python -B apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier/inspect.py --check
```

The checker locates the original and provenance relative to its own directory, so the same absolute script path can be invoked from a different working directory. `--check` performs no writes; it also verifies every sealed member. `--write` is only a create-only generation option and refuses a sealed directory. Retained source identities and output bytes must match exactly. No SDK installation, network request, RISC-V execution, emulator, flash operation, TSL9 identity material or native/D change is part of this work.
