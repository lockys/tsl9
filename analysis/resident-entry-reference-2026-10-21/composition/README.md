# Resident entry composition / Resident 入口合成

This independently links the existing ID2966 reset contract, Dec2023 V1.31 candidate resident-entry implementation, reset handoff bridge, and reference-copy implementation. Both C11 and C++17 pass 17 groups / 480,259 assertions; four actually compiled negative cases are rejected. It executes only these own host models, compiled with MSVC `/W4 /WX`. It does not execute or emulate original/rebuilt target instructions. The synthetic providers share RAM, byte known masks and a CSR bank.

本測試實際連結既有 ID2966 reset contract、Dec2023 V1.31 候選 resident-entry、reset handoff bridge 與 reference-copy 實作。C11 與 C++17 各通過 17 組／480,259 項檢查，四個真正編譯的負例均被拒絕。只執行這些自行重建的 host 模型，以 MSVC `/W4 /WX` 編譯；不執行或仿真原始／重建目標指令。合成 providers 共用 RAM、逐 byte known mask 與 CSR bank。

The harness reads the actual Runtime BIN (76,800 bytes), candidate primary carrier (191,078 bytes, SHA `133d3705…15a22`) and separate actual 136-byte tail (`7416a8d7…b450`). It never uses ledger text as the bytes. Full hashes and all 12 actual source/header/harness dependencies are recorded in the receipts and independently rehashed by `check-composition.py`.

Harness 直接讀取實際 Runtime BIN（76,800 bytes）、候選主段（191,078 bytes，SHA `133d3705…15a22`）及獨立的原始 136-byte 尾段（`7416a8d7…b450`），不以 ledger 文字代替來源 bytes。完整 hash 與 12 份實際 source/header/harness 相依檔記錄於收據，並由 checker 獨立重新計算。

The source-bound limitation remains decisive: primary-only stops at `0x6EAA4`; primary plus captured tail stops at `0x6EB2C`, with 34 completed second-copy words. Both strict cases perform zero zero-helper writes and zero MRET requests. A later zero overwrite does not justify skipping the missing four-byte read. The original carrier files remain unchanged.

來源限制仍然成立：只有主段時停止於 `0x6EAA4`；加上已保存尾段後停止於 `0x6EB2C`，第二次 word-copy 完成 34 words。兩個嚴格情境都沒有 zero-helper 寫入或 MRET request。後續 zero 會覆寫目的位址，並不能合理化略過缺少的四-byte 讀取；原 carrier 檔案完全未改。

Only a separately labelled synthetic provider returns an unknown-mask word at the missing address. Under that premise the real models produce 12 seed words, 2,957 first-copy words, 35 second-copy words and 456 zero words. BIND independently attests the installed 18+30 helper bytes in shared RAM against the actual primary bytes. Changed/unknown helper bytes halt. Fresh stack RA, MSTATUS OR preservation, fresh known/unknown MEPC at MRET, provider HALT/TRANSFER and both budget layers have explicit cases. Reset's own limit remains `RC_OBSERVATION_LIMIT`; an RI inner limit maps through the frozen reset callback logic to `RC_HALT/RC_PROVIDER_UNKNOWN`.

只有另外標示的合成 provider 會在缺失位址回傳 known mask 為零的 word。在此條件下，真正模型產生 12 seed words、2,957 首次 copy words、35 第二次 copy words 及 456 zero words。BIND 以實際主段 bytes 獨立比對共享 RAM 中的 18+30 helper bytes；已改變或 unknown 的 helper 都會停止。測試明列 fresh stack RA、MSTATUS OR 保留、MRET 時 fresh known／unknown MEPC、provider HALT／TRANSFER，以及兩層 budget。Reset 自身上限保留 `RC_OBSERVATION_LIMIT`；RI 內層上限經凍結的 reset callback 邏輯後成為 `RC_HALT/RC_PROVIDER_UNKNOWN`。

After observing the conditional MRET boundary, a separate explicit host-selected call attests the installed 58-byte RP body at RAM `0x20000332` and invokes the actual reference-copy implementation using the same RAM. Forward overlap produces `AAAAA`, four stores and 13 effects, with MMIO restoration. This is a host composition check, not an inferred original Runtime path after MRET.

在觀察條件式 MRET 邊界後，另外由 host 明確選取的呼叫會比對 RAM `0x20000332` 的 58-byte RP body，並以同一 RAM 呼叫真正 reference-copy 實作。正向重疊 copy 產生 `AAAAA`、四次 stores、13 effects，並恢復 MMIO。這是 host composition 檢查，不推定 MRET 後原 Runtime 的實際執行路徑。

Two compiled mutation classes are rejected in both languages: skipping the missing source read fails the first-zero-write prior-unknown-word invariant; bypassing initialization failure attempts MRET with an invalid GP/SP/RA frame and fails that gate. Compilation failure is never counted as a rejection. Initial attempts whose runner expected a later outer HALT gate are preserved and explicitly superseded; their actual earlier assertion failures are retained. No parent source was changed.

兩種真正編譯的變異在兩種語言都被拒絕：略過缺失來源讀取，會在首次 zero-write 的「先前 unknown word 必須已寫入」條件失敗；忽略初始化失敗，會在 GP／SP／RA frame 不成立時嘗試 MRET 而失敗。編譯失敗不計為拒絕證據。早期 runner 預期較晚的 outer HALT gate，其實較早觸發 assertion 的嘗試全部保留並明列 superseded；未改動任何 parent source。

Read-only replay (no executable launch):

唯讀重播（不啟動任何 executable）：

```powershell
python -X utf8 -B apk-analysis/tsl9-resident-entry-reference-2026-10-21/composition/check-composition.py --check
```

`--repo-root <path>` selects a relocated source tree. `review.json` contains exact final counts and canonical receipt paths; `seal.json` binds all scope members. Fresh synthetic host rebuilds use `verify.ps1` and `-Cpp`; `-Countercase skip-missing-read` or `early-mret` produces isolated new mutant builds.

可用 `--repo-root <path>` 指定搬移後的來源樹。`review.json` 列最終精確計數與 canonical 收據路徑；`seal.json` 綁定 scope 全部 members。若要重新編譯合成 host 測試，使用 `verify.ps1`／`-Cpp`；`-Countercase skip-missing-read` 或 `early-mret` 會產生獨立的新變異 build。

The public reference candidate is not proof of the installed physical resident. Clock, MMIO, memory, RETURN and MRET callbacks are explicit synthetic premises. Actual physical IRQ behavior, RAM capacity, instruction coherence, resident ABI, Flash/BLE/OTA readiness remain unknown. Original native ROM UND remains unresolved; numeric ADDRESS-WITNESS is not a provider. No network, actual UID, hardware access, target execution/emulation or new BIN is used.

公開 reference candidate 不能證明實際安裝的 resident 身分。Clock、MMIO、memory、RETURN 與 MRET callbacks 都是明示合成前提。實體 IRQ、RAM 容量、指令一致性、resident ABI、Flash／BLE／OTA 就緒狀態仍未知。原 native ROM UND 仍未解決；數字 ADDRESS-WITNESS 並非 provider。本 scope 沒有網路、真 UID、硬體操作、目標執行／仿真，亦未產新 BIN。
