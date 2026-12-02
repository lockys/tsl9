# V4.1.60 runtime reuse audit / Runtime 重用稽核

The selected ID2966 source (`0ee64183…fb667`, 76,800 bytes) already has exact native inline-assembly storage for all four requested spans. This audit found no exact readable V4.1.60 C implementation of the four entries in its bounded existing-source snapshot. It adds evidence and a static checker, not a new engine or provider.

所選 ID2966 原檔（`0ee64183…fb667`，76,800 bytes）已有這四段逐 byte 相同的 native inline-assembly 儲存。本次在限定的既有來源快照內，未找到四入口對應的可讀 V4.1.60 C 實作。本 scope 只增加證據與靜態 checker，不新增 engine 或 provider。

| Entry / 入口 | Source span / 原區段 | Bytes | Existing role / 既有角色 |
|---|---|---:|---|
| main | `9008..901A` | 18 | Captured FUNC storage / 捕獲 FUNC 儲存 |
| init | `9250..9290` | 64 | Captured FUNC storage / 捕獲 FUNC 儲存 |
| loop | `8180..81AA` | 42 | Captured FUNC storage / 捕獲 FUNC 儲存 |
| dispatcher | `901A..907A` | 96 | Conditional NOTYPE storage / 條件式 NOTYPE 儲存 |

The 220 bytes contain 80 complete source instructions. `source-map.json` preserves exact raw bytes, VA, widths and focused r2 disassembly, plus exact existing C function slices and source hashes. The 691-allocation / 8,280-RELA current ELF is independently parsed in C/C++ modes: main/init/loop are FUNC18/64/42. Dispatcher canonical `address_901a` and private `conditional_code_901a` are already defined at the same real section/value as GLOBAL NOTYPE0, size0. This is storage-address identity, not established resident invocation or C ABI. Only `rom_entry` is truly UND; numeric witness ABS40000 is not its implementation.

220 bytes 共 80 條完整原指令。`source-map.json` 保存確切原 bytes、VA、指令寬度、限定 r2 反組譯，以及既有 C 函式片段與來源 hash。Checker 獨立解析當前 C／C++ ELF 的 691 allocations／8,280 RELA：main／init／loop 為 FUNC18／64／42。Dispatcher canonical `address_901a` 與 private `conditional_code_901a` 已在同一真 section／value 定義為 GLOBAL NOTYPE0、size0；這只是儲存位址身分，不等於已證 resident 呼叫或 C ABI。真正 UND 僅剩 `rom_entry`；numeric witness 的 ABS40000 並非其實作。

The old `feature.c` / `tf_dispatch` cannot serve as the new provider. Its startup copies 136 bytes from 1A7E0 and clears 20004088..C950; ID2966 reset uses 128 bytes from 1AB60 and 20004080..C958. The old dispatcher reads argument before mode, whereas V4.1.60 reads mode at 9044 before argument at 9048. Its void delivery hook and unknown counter cannot carry typed HALT/TRANSFER/frame effects. `rom_kernel` also explicitly requires the V1.30 profile and must not be silently reused for the Dec2023 V1.31 reference.

舊 `feature.c`／`tf_dispatch` 不能作新 provider。其 startup 從 1A7E0 複製 136 bytes、清除 20004088..C950；ID2966 reset 則從 1AB60 複製 128 bytes、清除 20004080..C958。舊 dispatcher 先讀 argument 再讀 mode；V4.1.60 則在 9044 先讀 mode、9048 才讀 argument。它的 void delivery hook 與 unknown 計數器無法表達 typed HALT／TRANSFER／frame 效果。`rom_kernel` 亦明確限定 V1.30 profile，不可默默套至 Dec2023 V1.31 reference。

For a new typed model, reuse the existing reset/RI memory and CSR provider seam. Strict captured main+tail still halts at missing 6EB2C with zero zero-helper writes and zero MRET; there is no source-complete activation of main. A separately explicit synthetic unknown-word provider can reach RI's terminal MRET observation. Admission of 9008 then requires a fresh fully known MEPC=9008 and declared shared GP/SP/RA state; MRET does not create a new ordinary call or RA. Selected reference completion gives GP20004000/SP20010000/RA6DEBE under those providers, not a physical ABI guarantee.

新 typed 模型應重用既有 reset／RI 的 memory、CSR provider 接縫。嚴格保存主段加尾段仍在缺失 6EB2C 停止，沒有 zero-helper 寫入或 MRET，因此不能聲稱來源完整地進入 main。只有另外明示的合成 unknown-word provider 可到達 RI terminal MRET 觀察邊界。之後若要接 9008，須 fresh、全 known 的 MEPC=9008 與明定的共享 GP／SP／RA 狀態；MRET 不會創造新的 ordinary call 或 RA。所選 reference 在那些 providers 下完成時 GP20004000／SP20010000／RA6DEBE，仍非實體 ABI 保證。

Main creates a 16-byte frame and saves RA at +12. Its calls return to 900E and 9012. Init creates another 16-byte frame, makes fourteen ordered calls, freshly restores RA/SP, then tail-delegates to 17BF6. That tail needs a genuine typed provider. Loop allocates 16 bytes, holds s0=AAAA/s1=40003000/s2=20000000 across calls, freshly loads RAM0, calls that pointer, calls17002 and12C58, stores live s0 through live s1, and jumps back. It has no normal return; an observation budget is not successful main completion.

Main 建立 16-byte frame，RA 存於 +12；兩次 call 分別返回 900E、9012。Init 再建立 16-byte frame、依序呼叫十四次、fresh 還原 RA／SP，接著 tail-delegate 至 17BF6；此 tail 需要真正 typed provider。Loop 配置 16 bytes，跨 call 保有 s0=AAAA／s1=40003000／s2=20000000，fresh 讀取 RAM0、呼叫其指標，再 call17002、12C58，透過 live s1 寫入 live s0，最後回跳。它沒有 normal return；觀察預算用盡不等於 main 成功完成。

Dispatcher scans event bits0..14 at registry2000BE08 with stride12. A null callback consumes the selected bit without reading mode/argument. A nonnull callback reads mode then argument, clears +4/+8 before the call for mode0, and calls a3 at9058 with a0=argument. Callback a0 return is overwritten, but live s0/s1/SP still affect the result and epilogue. Preserve live register mutations or state a callee-preservation premise; HALT/TRANSFER must suppress later effects. Fresh stack restores and low16 return are explicit. Loop RAM0 is not statically proven to select this dispatcher.

Dispatcher 以 registry2000BE08、stride12 掃描 event bits0..14。若 callback 為 null，直接消耗選中 bit，不讀 mode／argument；非 null 才依序讀 mode、argument，mode0 在呼叫前清除 +4／+8，並於 9058 以 a0=argument 呼叫 a3。Callback 的 a0 回傳值會被覆寫，但 live s0／s1／SP 仍影響結果及 epilogue。模型須保留 live register 變動或明示 callee-preservation 前提；HALT／TRANSFER 應阻止後續效果。Fresh stack restores、low16 回傳均需明確表達。Loop 的 RAM0 並未被靜態證明必定選取此 dispatcher。

Read-only replay / 唯讀重播：

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-runtime-loop-2026-10-21/reuse/check-reuse.py --check
```

`--repo-root <path>` supports a relocated source tree. Fourteen in-memory raw/source/symbol negative fixtures are rejected, including changed frame/call/stride/registry fields, fake ABS resident/provider and NOTYPE-to-FUNC promotion. These are static checker tests, not compiled mutations or target execution. The source inventory is a bounded snapshot; it is not a global absence proof. No old source, ROOT, D, sealed scope or native artifact was changed. Physical resident identity, IRQ/C ABI, memory and callee contracts, target execution and OTA readiness remain unproved.

`--repo-root <path>` 可指定搬移後來源樹。十四個 in-memory raw／source／symbol 負例均被拒絕，包含 frame／call／stride／registry 變更、偽 ABS resident／provider 與 NOTYPE 升 FUNC。這些是靜態 checker 測試，不是編譯變異或目標執行。來源 inventory 只是限定快照，並非全域不存在證明。未改舊 source、ROOT、D、sealed scope 或 native artifact。實際 resident 身分、IRQ／C ABI、memory 與 callee 契約、目標執行與 OTA 就緒狀態仍未證。
