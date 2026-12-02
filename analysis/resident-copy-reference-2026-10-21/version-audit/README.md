# Resident copy reference / version and reuse audit

The saved December2023 V1.31 reference has a real mapped58-byte copy body. Its bytes match the previously saved V1.30 copy region exactly, SHA256 `558a82658cb54901945d4c2884f2e87e763f64d57c0cafa831307beb44ae0c36`. That narrow equality does not make the whole V1.30 host profile suitable for V1.31, and neither reference identifies the original BOOT's physical resident.

The current original Intel HEX is independently checksum/address parsed and bound to SHA `11d849ac…24bb5` / Git blob `13202d16…571`. Its complete contiguous primary carrier is191,078 bytes, SHA `133d3705…15a22`; every primary byte is verified against the sparse HEX, without hole filling. Slot4004C contains RAM20000332. Entry40000→6DE7E copies the48-byte helpers from40280 toRAM20000010; init6DE0C calls the first helper with source402B0 and destination20000040. The helper uses an inclusive last-word comparison, with current lastword20002E70. Thus RAM20000332 maps to Flash402B0+(332−40)=405A2. The copy body is Flash[405A2,405DC), RAM[20000332,2000036C).

V1.30's source-provenanced saved raw decode and contract report the same slot/source/body, but entry6DD04 and initializer6DC92 differ from V1.31's6DE7E/6DE0C. Its entire original HEX is not freshly available/reverified in this audit; the58-byte equality is checked from saved raw bytes, not assumed from version names or addresses. Existing `RC_WCH_64BE955_V130` gating must remain unchanged. The V1.31 marker is reached through40034→6E6A0 and is the complete `CH32V20x_BLE_LIB_V1.31`, not the original runtime's shorter V1.3 prefix.

The18 instructions in the copy body express:

1. At RAM336 read32[4002420C] intoa4;33A writes zero there;33E FENCE.I. These occur before pointer/length guards.
2. Null destination342, null source344 or zero length348 goes to the common restore path, without payload reads/writes.
3. For ascending indexi,354 computes source+i,358 LBU,35C computes destination+i,360 increments the index,362 SB,366 repeats while index!=length. No backward path or whole-copy snapshot appears. Overlap with destination>source may change later source reads; this is not a memmove-equivalence claim.
4.34E restores the saved MMIO word,352 RET. No post-restore FENCE.I appears. The explicit body writes onlya3/a4/a5/a6; a0 retains entrydst, but the declared candidate API is void. Register effects do not by themselves prove physical ABI, memory alias safety or interrupt behavior.

The existing host sources have useful partial seams, but no exposed complete slot76 implementation with these primitive effects:

- `rom_candidate` and `rom_kernel` are selected V1.30 heap/task/timer/clock reconstructions, not a V1.31 copy adapter. Their profile checks are explicit.
- `ram_bridge.general_invoke`'s opted-in GB_ROM_COPY branch performs a forward byte loop with known masks, optional external reads and candidate null/zero/incidental-a0 shortcuts. It omits this copy body's MMIO-save/clear/FENCE/restore sequence and does not expose per-byte provider nonreturn flow.
- `general_ble` already emits typed slot76 requests, including the abstract OUT-buffer8+6 identity requests. It delegates effects. `external_copy` is an older void callback, so it cannot represent HALT/TRANSFER correctly by itself.
- Feature-level `memory_contracts` and host `memcpy`/`memset` calls are synthetic assumptions, not resident implementations.

A new copy seam can therefore be independent and small: explicitly select this verified V1.31 reference descriptor/body hash; use numeric typed memory/MMIO/FENCE effects with known masks and live order; retain a host observation bound and HALT/TRANSFER prefixes. The existing UB_COPY request already carries destination/source/count, raw and normalized slot target and continuation. Bind it only to an explicitly selected20000332 reference after its mapping conditions are supplied. BC_INDIRECT_COPY can use the same explicit provider. Do not replace `RC_WCH_64BE955_V130`, pretend the physical slot was read, supply physical UID data, or treat the incidental a0 bitpattern as a promised C return value.

`source-map.json` preserves four focused V1.31 disassemblies, legacy raw regions and ten exact existing-source functions. The portable checker re-parses the saved HEX, checks raw operands/mapping, compares all58 bytes, validates source snippets and rejects seven in-memory operand mutants. It does not execute/emulate candidate instructions or run any old script that fetches data.

```powershell
python -X utf8 -B apk-analysis/tsl9-resident-copy-reference-2026-10-21/version-audit/check-version.py --check
```

Portable path options are `--carrier`, `--hex`, `--legacy-decode`, `--legacy-contract` and `--model-source`. Read-only replay needs no r2; r2 was used only to prepare focused source rows. The audit does not provide a new copy implementation, target provider, original resident identity, physical MMIO success, UID packet or OTA-readiness claim. ROOT, D and older sealed scopes remain unchanged.
