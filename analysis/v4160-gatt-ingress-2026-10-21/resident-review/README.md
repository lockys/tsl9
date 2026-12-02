# GATT resident candidate and fixed12-byte consumer

The bounded static checks pass. They establish original numeric operands and a strong candidate SDK layout correlation, not runtime resident dispatch, original C ABI or a physical chip SKU. All31 inherited canonical contracts remain true UND in both current620-allocation artifacts; this scope adds no provider or product code.

## Callback and attribute layout

The saved official header is `apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h`, SHA256 `fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e`, V1.40 dated2024/01/02. Its manifest pins [openwch/ch32v20x commit baef005](https://github.com/openwch/ch32v20x/blob/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/BLE/LIB/wchble_rom.h). No additional WCH archive/library was obtained or assumed. Existing RV32 clang performed syntax-only checks of22 assertions; no target instructions were produced or run. `layout-probe.c` and `layout.json` preserve source/dependency/compiler hashes and command.

| Original evidence | Saved SDK candidate | What remains unproved |
|---|---|---|
| Raw19DFC12B is LE32 `[0,888C,0]`; pointer to this record is formed at8FBC/8FC0. | Header1823-1828 `gattServiceCBs_t`: three pointers at0/4/8, size12. Candidate NULL read / write888C / NULL authorize. | Resident reads these fields or calls888C with this ABI. Canonical19DFC remains UND. |
| 8F5E sets s0=40000;8FB8 loads pointer from s0+304;8FC4/8FC6/8FC8 supply a2=16,a1=4,a0=gp;8FCC indirect call. | Header3988-3991 RegisterService(attrs,count,keysize,callbacks), JT63=40034+63*4=40130. | Actual slot word/implementation, registration result, memory lifetime or handle assignment. The immediate continuation does not check the returned a0. |
| 888C reads byte pAttr+8, AND32; set bit leads8A52 return8. | Header605-612 AUTHOR_WRITE=32 and566 INSUFFICIENT_AUTHOR=8. | Physical authorization/encryption behavior or upstream resident checks. |
| 8898 reads byte pAttr+0 and requires2;88A6 loads pointer+4,88B0 loads UUID16 through it. | Header1702-1720: type.len0, type.uuid4; attribute size16 on candidate RV32. | Actual initialized UUID contents except explicit local2902 comparison. No FFFx value is inferred. |
| 88CE reads pointer gp+36;88D8 reads handle pAttr+10 and compares u16[gp+42]. | Candidate third attribute's uuid and handle when array base is gp:2*16+4 and2*16+10. | Actual GP table initial bytes, dynamic ownership or resident-updated handles. |
| No pAttr+12 value-pointer load in this body. | Candidate pValue offset12. | This field's live value or local use; its layout alone is not an observed read. |
| 8900/8902/8904 save a0/a2/a3; a1 is attribute-like. | WriteCB declaration1793-1794: connection,attribute,data,len,offset,method. | Original calling convention or all register preservation. Normal parse path does not locally validate candidate offset/method. |
| UUID2902 goes to88C2 slot40144, sets a5=1, tail JR88C8. | Header4092-4094 CCC write helper, JT68=40144; validCfg is sixth argument. | Its raw return/status, transfer, mutation and original ABI. Do not force a normal zero result. |

Copy/free/allocation candidate arithmetic also matches4004C/40068/40070 (JT6/13/15), but those macros describe saved SDK declarations. A raw load through a nominal slot proves only the request operands, not the actual function or resident contents. The saved header's V1.40 does not identify a V1.3 resident image.

## Fixed12-byte original copy consumer

Original155AE sets a2=12;155B0/155B4 computes a1=19DD4;155B8 sets a0=SP+4;155BA directly calls19BF0. Source interval `[19DD4,19DE0)` has SHA256 `76e5f0882185ae8f8e390d80c35d3a878efb33b3c50eca2ec1498ea3cb986535`. Both current numeric witnesses have **zero allocated overlap** with these12 bytes. No string terminator or guessed object size was used.

The existing182-byte helper19BF0 is already real captured code. Its raw guards/loads were checked against the fixed BIN and the sealed earlier copy-source proof. Under the observed caller setup, destination D>=32, no D+12 uint32 wrap and valid normally returning accesses, source mod4=0 yields either three LW at source offsets0/4/8 when destination is aligned, or12 LBU when modulo4 differs. The aligned-end-minus32 guard skips the36-byte unroll. Each case's exact read union is `[0,12)`. `review.json` enumerates all four destination modulo cases. This is a conditional source-read extent, not proof of physical SP/RAM, original complete C object, alias-free copy or all arbitrary incoming register contexts.

## Replay and boundaries

```powershell
python -B "C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea\apk-analysis\tsl9-v4160-gatt-ingress-2026-10-21\resident-review\inspect.py" --workspace "C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea" --check
```

Replay is static/read-only: it checks selected raw rows against the original source, header/layout evidence, the immutable620-stage artifacts, true UND metadata, copy source coverage and interval algebra. It does not recompile, execute/emulate target code, invoke network/hardware or write ROOT/D. Raw source rows were snapshotted from the still-growing native triage and independently bound to the original BIN; that draft is not treated as a final native integration. No full attribute initial-value reconstruction, resident invocation, service lifetime/IRQ proof or OTA readiness is claimed.
