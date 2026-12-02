# System clock query reuse / 系統時脈查詢重用

The selected ID2966 V4.1.60 source has two existing native inline-assembly carriers: 18834..188E2,174B/58 instructions, and1973C..19764,40B/11 instructions. Total214B/69. Both current C/C++ RV32 objects independently retain the exact original bytes as bounded FUNC174/FUNC40 storage. Current691 allocations/8,280RELA and the one real resident UND remain unchanged. No readable semantic implementation of these bodies existed in the audited legacy set; the parent is creating SF as this round's new implementation.

所選 ID2966 V4.1.60 已有兩段 native inline-assembly carrier：18834..188E2，174B／58 指令；1973C..19764，40B／11 指令，合214B／69。Checker 獨立核對當前 C／C++ RV32 objects，兩者保留確切原 bytes，角色為有界 FUNC174／FUNC40 儲存。原691 allocations／8,280RELA 與唯一 resident UND 不變。限定的舊來源中沒有這兩段的可讀語意實作；parent 本輪新增 SF。

The prior readable `vc_clock` covers1874A..18834, with exclusive end18834. It is a different reset-time helper and must not be called again as a replacement for init9254. Query18834 has no stack frame/direct callee and writes neither SP,RA nor A0. It selects nominal numeric bases, writes GP+108, freshly reads prescale state and an actual initialized byte at GP+64+index0..15, freshly reloads GP+108, shifts by the table byte's low5 bits and writes again. After the first RET at18876 there are106 more bytes of reachable cold branches; they cannot be truncated.

舊可讀 `vc_clock` 涵蓋1874A..18834，終點18834不含在內。它是另一個 reset-time helper，不能再次呼叫以代替 init9254。Query18834 沒有 stack frame／直接 callee，不寫 SP、RA、A0。它選取 nominal 數值 base、寫 GP+108，再 fresh 讀 prescale 與實際 initializer 的 GP+64+index0..15 byte；接著 fresh 重讀 GP+108，以表值低5 bits 作 shift 後再寫。首個 RET18876 之後尚有106 bytes 可達 cold branches，不能截斷。

Derived1973C freshly reads32[GP+108], performs unsigned DIVU8000000 then AND255, writes one byte GP+382, multiplies that already-truncated byte by1000 and writes a halfword GP+380. It also leaves SP/RA/A0 untouched. These are software numeric results, not measured hardware frequency or a C return-frequency scalar.

Derived1973C fresh 讀32[GP+108]，先 unsigned DIVU8000000、再 AND255，寫 byte GP+382；接著將已截成 byte 的值乘1000，寫 halfword GP+380。同樣不改 SP／RA／A0。這些是軟體數值結果，不是硬體實測頻率，也不是 C 回傳頻率 scalar。

The minimal bridge is ML9254→18834 with explicit returned_to9258 and ML925C→1973C with returned_to9260, retaining all represented live registers and known masks. The intermediate9A42 remains an opaque whole-callee provider that may change GP/global memory. Do not cache the earlier clock result, replace the initializer table by an SDK constant, discard partial writes on HALT/TRANSFER/LIMIT, or interpret returned status as proved control identity. Strict captured RI still cannot reach main; only a separately explicit synthetic missing-word premise can test the later composition.

最小橋接為 ML9254→18834、明確 returned_to9258，以及 ML925C→1973C、returned_to9260，保留全部表示出的 live registers／known masks。中間9A42 仍為 opaque whole-callee provider，可以改 GP／global memory。不能快取較早 clock 結果、以 SDK 常數取代 initializer table、丟棄 HALT／TRANSFER／LIMIT 前的部分 writes，或將 returned status 當作已證控制目標相同。嚴格 captured RI 仍不能到 main；只有另列的合成 missing-word 前提能測後續合成。

Saved CH32V20x register headers are only candidate address-layout clues. They do not identify the installed MCU, crystal, resident, IRQ/C ABI or real MMIO behavior. No other-version BIN substitution was needed. Ten in-memory static operand mutants are rejected; no host model, target code, CPU emulator, hardware or network is executed by this checker.

本機 CH32V20x header 只是候選 register address-layout 線索，不能識別實際 MCU、crystal、resident、IRQ／C ABI 或真 MMIO 行為。沒有借用其他版本 BIN。十個 in-memory 靜態 operand 負例均拒絕；此 checker 不執行 host model、target code、CPU emulator、硬體或網路。

Read-only replay / 唯讀重播：

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-system-clock-query-2026-10-21/reuse/check-reuse.py --check
```

`--repo-root <path>` supports relocated source trees. `source-map.json` retains full source bytes/instruction boundaries, candidate-header and legacy-source hashes; `review.json` lists actual ELF metadata, source effects, bridge limits and all negative reasons. No ROOT/D/old sealed source was changed.

`--repo-root <path>` 可指定搬移後來源樹。`source-map.json` 保存完整原 bytes／指令邊界、候選 header 與舊來源 hash；`review.json` 列實際 ELF metadata、source effects、橋接限制及全部負例原因。未改 ROOT／D／舊封存來源。
