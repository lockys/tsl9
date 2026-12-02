# B0B0：14 個 undefined 之後的真實 provider / Real providers after the 14-symbol baseline

**INCOMPLETE_FAIL_CLOSED** — 全部工作離線，沒有 Git、網路、安裝或執行／模擬 target；沒有修改正式 source。入口 `run.py` 在 replay 相符和任何失敗時都 exit 1；`-r` 的成功不是 strict final link 成功。

## 方法 / Method

入口 `run.py` 先以硬編碼 SHA-256 驗證讀取的 `verify.py` bytes，再對同一份 bytes `compile`/`exec`；載入錯誤只輸出遮蔽訊息。直接執行 `verify.py` 不能在其頂層執行前驗證自己。此硬編碼是本地快照，非外部信任根。在上一實驗 `v.run()` **之前**及每次工具 subprocess 前後，本實驗 preflight 本實驗 verifier/evidence 快照、上一實驗 verifier/evidence、兩個 manifest、BIN、spec、ELF parser、工具、header、上一實驗 candidate pins 及包括最後一批在內的 17 個 provider source bytes；執行後再檢查一次。`scan-pins.json` 另固定上一實驗 `sources()` 實際掃描範圍：`src` 遞迴中所有符合 `.c/.h/.cpp/.cc/.S/.s` 且 `is_file()` 的 173 個路徑及各檔 SHA-256（包含 manifest 外檔案）。preflight 比對完整清單與每檔內容，清單本身的 hash 在 `pins.json`。先保存經驗證 bytes，上一實驗的來源掃描改用本實驗臨時副本，掃描前後比對副本完整清單及 bytes；原始樹也在 subprocess 前後重檢。`pins.json` 是本地快照而非外部信任根。重檢和可寫臨時副本無法排除檢查瞬間與使用之間短暫改動後還原、同時修改副本、工具/環境被替換或中斷執行等 TOCTOU；不能視為對抗有權修改本機的攻擊者。若需要更強保證，需受信任的唯讀隔離快照及工具鏈。上一實驗的臨時目錄重定向到本實驗，不寫入上一實驗。重播並完整比較上一實驗的 pinned verifier 和 `evidence.json`，包括原 BIN、spec、兩個 manifest 的 hash、B0B0 原始 bytes、split guard、兩種語言、原始 relocation、真實 BD46 選定子圖及其 BIN bytes。再重建相同 split + 實驗 leaf + 真實 reset-data + 真實 continuations 的 **14 undefined** 基線。leaf 的 `destination` 仍是實驗替代 leaf 的 undefined，不假裝是真實 RAM 定義。接著依序將下表 **整個** manifest `native_units` object 加入 cumulative `ld.lld -r --no-relax`；不 GC、不提供 ABS、alias、stub 或忽略 undefined。每個 unit 使用 manifest 對應 profile 的 C11 / C++17 原始 flags；實際 source bytes 先比對 manifest SHA-256，編譯使用核對後的同一批 bytes。每次 clang/LLD 前後校驗工具 hash、限定 `stdint.h` 及 include trace，其他細節和環境限制沿用上一實驗。

`evidence.json` 的 `input_definitions` 依 name 對應原輸入 object 的 definition records list（保留 multiplicity）：object label、symbol table section index、symbol index、strong/weak binding、數字 ELF type、section index/name、value 和 size；只納入 named global/weak 的實際 section definitions，不納入 ABS/common。每批 `provider_definition_records` 同樣保留逐筆資料。各模式、各批另記錄 source hash、profile/flags、provider undefined、每個 undefined 的輸入 ET_REL RELA 原始位置、每批 before/after/resolved/introduced、累積 `defined_union` 和 **曾新增** `introduced_union`，以及全部當批剩餘 undefined 在所有原輸入 object 的 relocation。位置包括 object label、被修補 section、section 相對 offset、RELA section、entry index、object file offset、數字 relocation type、symbol 和 addend；它們不是 BIN 原址或合併 object 的 offset。每批 LLD 前後重新核對所有累積原始 ET_REL（包括不直接傳給 LLD 的先前 object）、本批 provider 和 cumulative stage 的 bytes SHA-256；baseline、strict 與 provider duplicate 也核對其相應輸入。JSON 記錄 baseline 原始 object、各批原始 object、累積輸入與成功輸出 stage 的 SHA-256，replay 全量比對。這些檢查仍非原子隔離。檔案 offsets 僅適用此次固定工具和 flags。並非所有已解析符號或 local anchor 的 relocation inventory；type 是 ELF 的數字值。`introduced_union` 包括後續已解決的名稱，不等於最終 undefined。

The pinned previous experiment is replayed and compared before rebuilding its 14-undefined baseline. Each row adds one **whole**, hash-verified manifest native unit with its actual per-language manifest profile to the cumulative partial link. No fake providers, ABS, aliases, GC or ignore-undefined option are used. The JSON records per-provider definitions and raw input undefined RELAs, the changes and cumulative definition/new-name unions, and all input RELAs for each stage's remaining undefineds. Offsets refer to the compiled input ET_REL, not firmware addresses. The experiment leaf is still a candidate with an unresolved `destination`, not a claimed real RAM provider.

## 量測結果 / Measurements

兩種語言的計數相同；每行的 resolved 與 new 是相對**上一批 undefined set** 的差集。完整名稱、來源位置與所有批次 union 請看 `evidence.json`。17 個真實不同 provider 依此順序均成功 partial link、沒有觀察到 duplicate；這不證其他 unit 組合無 duplicate。

| native source (`src/native/receive/`) | resolved | 新增 / new | 剩餘 / remaining |
|---|---:|---:|---:|
| baseline | — | — | 14 |
| `record_dispatch.c` | 1 | 4 | 17 |
| `state_access.c` | 1 | 1 | 17 |
| `rom_dependencies.c` | 1 | 6 | 22 |
| `callback_completion.c` | 1 | 3 | 24 |
| `scheduler.c` | 1 | 0 | 23 |
| `callback_table.c` | 1 | 0 | 22 |
| `callback_providers.c` | 1 | 12 | 33 |
| `output_dependencies.c` | 1 | 0 | 32 |
| `action_primitives.c` | 1 | 5 | 36 |
| `record_actions.c` | 1 | 5 | 40 |
| `record_predicate.c` | 1 | 0 | 39 |
| `peripheral_write.c` | 1 | 0 | 38 |
| `tagged_dispatch.c` | 1 | 4 | 41 |
| `record_program.c` | 3 | 0 | 38 |
| `state_leaf_reads.c` | 3 | 0 | 35 |
| `state_controls.c` | 1 | 5 | 39 |
| `state_events.c` | 1 | 28 | 66 |

例如 queue `tsl9_queue_external_12a08` 在第一批被定義，不再是 undefined，但 `record_dispatch.c` 增加 4 名；末批 `state_events.c` 解決 `tsl9_state_external_13c4e` 卻引入 28 名。完整 17 批後 named undefined 為 **66**，歷經批次新增的 name 聯集為 **73**，累積實際 global/weak section definition 名稱聯集為 **898**。這些計數是本次特定輸入和順序的 symbol 集合，不是完整 firmware inventory；同名定義只證連結解析，並不證 ABI、控制流、真實記憶體配置或 byte-for-byte 等價。原來的三個 pool 名仍 undefined，其 source 不是 manifest native unit；`destination` 也仍 undefined。不要把其他 provider 的全 object 或其地址宣稱已與 BIN 逐 byte 核對：本次實際 BIN 比對只沿用前一實驗對 B0B0 和選定 BD46/F030 子圖的範圍。

Both language modes have the same counts above. The final graph still has 66 named undefineds, with 73 names ever introduced and 898 cumulative global/weak section definitions. This is a bounded link inventory, not evidence of firmware closure, ABI, placement, semantics, or byte equivalence for the newly added providers. The three pool names and experimental `destination` remain unresolved. The previous experiment's explicit BIN checks cover B0B0 and the selected BD46/F030 subgraph only.

最後以累積 object 做 strict link，`--error-limit=0` 並核對完整診斷的預期行結構及 symbol 集合恰為 66；任何額外錯誤、非預期行、非空 stdout 或 exit 不是精確的 1 均拒絕。partial link duplicate 和每個 provider duplicate 同樣檢查完整診斷及 strong 定義集合；上一實驗的 strict、missing 及 duplicate negative control 也做完整檢查（duplicate 取消 error limit）。診斷中的累積 object 只是合併後的 label，**不是來源**；`strict_input_relocations` 才是依各原始 object 的 RELA 列出來源。為避免外洩路徑或 source 原文，JSON 僅保存解析出的診斷 symbol 和 exit code，不保存工具原文；verifier 失敗訊息亦遮蔽細節。逐個將 17 個實際 provider object 各自重複輸入，兩語言均實際 duplicate，診斷名稱與該 object 的 strong definitions 相等；weak definitions 分開記錄。沒有在不同 provider 間觀察到 duplicate，不要混淆這兩種測試。上一實驗 replay 還檢查缺 BD46、重複 continuation、真實 relocation type mutation。

The cumulative object's strict diagnostic label is not provenance: `strict_input_relocations` records the original input RELAs. Each of the 17 actual provider objects was independently supplied twice: both modes produced duplicate errors matching its strong definition names. This does not imply duplicates between distinct providers. Raw tool diagnostics are withheld to avoid exposing local paths or source text.

## 重播 / Replay

```text
python -I -B -X utf8 experiments/v4160-b0b0-next-real-providers/run.py
python -I -B -O -X utf8 experiments/v4160-b0b0-next-real-providers/run.py
```

測試兩模式各 10 項、無 skip、測試 runner exit 0；入口設計上均 exit 1（`run-*.txt` 為測試紀錄，`verify-*.txt` 為入口紀錄）。測試惡意頂層寫檔/subprocess、source bytes 替換及 malformed source 的 fail-before-exec、原始 object bytes 變更或缺失時 linker 零呼叫、linker 後變更，以及異常 exit 2 拒絕。逐一對 preflight 實際讀取的所有路徑 mock missing/wrong（包含全部掃描檔、candidate、provider、manifest、BIN、工具及兩層 verifier/evidence），並驗證 subprocess 零呼叫；另 mock 掃描檔新增、刪除、變更，驗證零呼叫。另測兩次 subprocess 之間的 source mutation 阻止第二次呼叫、後驗 source mutation、完整診斷格式及夾帶錯誤拒絕、成功輸出精確字串與敏感輸出遮蔽、輸出 ledger mutation。ledger mutation 是快照干擾；object mutation 測試包括編譯出的實際先前 ET_REL（批次 linker 尚未呼叫）。測試使用 hash 後同一份 verifier bytes `compile`/`exec`，不載入 pyc；`-O` 指 Python 模式，不改 manifest compiler flags。

Tests pass in both Python modes; the verifier intentionally returns 1 in both. Every preflight-read path is tested missing and altered, and added/deleted/changed scan files are tested, with zero subprocess calls. The verified 173-file scan snapshot is consumed through a checked temporary copy. This is reproducibility checking, not atomic isolation or a defense against a concurrent local attacker.

固定 Windows NDK clang/LLD/header 路徑及 hash、Python/工具供應鏈、subprocess timeout、臨時檔清理和 TOCTOU 限制，詳見上一實驗 README；此處還依賴上一實驗 verifier/evidence 的固定 SHA。`evidence.json` 和 `test_verify.py` 是 snapshot 與測試，而非外部信任根。結果不證完整 firmware layout、runtime 行為或全局依賴閉合。
