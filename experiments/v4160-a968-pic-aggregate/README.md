# A968 PIC aggregate 隔離嘗試（未完成）

本實驗只在新建 run 的副本中拆分單元、更新 manifest、inventory、PIC flags、object 數與 `state_byte` unresolved 契約；不修改工作區既有 src 或 manifest。複製後與修改後皆運行原有 metadata 驗證邏輯，並以來源、leaf、manifest 和額外來源負例檢查 guard。leaf 快照在副本 manifest 重新 pin 前以固定 SHA-256 `9011f780da9a96f71e486a46bfa89e0f92f3f93e2197c21d92a5760ccbb58200` 驗證。此副本調整的 guard 常數及工具鏈本身並未由外部信任根認證；假設輸入與工具鏈執行期間無並行變動。

`run-02/tools.json` 記錄 clang、ld.lld、llvm-objcopy 的執行檔 SHA-256 和 `--version` 結果；讀取或執行錯誤也會記錄。建立 run 後的失敗階段及錯誤記錄於 `failure.json`，包括 aggregate 成功但審計尚未完成的預期非零退出。`run-02/attempt.json` 記錄真實完整 `verify-source-aggregate.py --compact-map --source-tx` 執行結果：C11 和 C++17 各 141 objects、72 aliases、9 個剩餘 undefined，原 aggregate 的 alias 和 unresolved 守衛均通過。`run-02/guard-checks.json` 記錄負例。source-tx 的 `verify-linked.py` 有一個 linker 負例僅檢查錯誤輸出含有特定 symbol 子字串；該 guard 不能排除同時存在其他 linker failures，不能視為精確診斷。原始 src 與該驗證器均未修改。這不是完整成功：原始 probe 尚未驗證所有原 symbols 唯一，也尚未進行 compact strict/link、最終連結後 14-byte 或完整映像比對。其後的唯讀 audit 結果見下文。因此腳本在 aggregate 成功後仍以非零狀態明確報錯；不可將產物視為可刷寫映像。沒有執行目標韌體、模擬器或硬體。

重播（須選擇不存在的直接子目錄）：

```powershell
python -B experiments/v4160-a968-pic-aggregate/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-a968-pic-aggregate/run-N
```

aggregate 的輸出先寫至系統暫存目錄，再複製到 run，記錄的命令之暫存路徑在執行結束後不再存在。參考 BIN 的長度和 SHA-256 在建立 run 前驗證，但目前只快照，aggregate 不消費它。

## 唯讀 aggregate audit

`python -B experiments/v4160-a968-pic-aggregate/audit.py` 輸出 JSON，任一檢查或 mutation 負例失敗時非零退出；不寫入輸入。`audit-result.json` 是本次結果。基線取自 `../v4160-a968-prelink-diff/objects`，其來源及建置方式見該目錄 README；腳本固定 C `71afed0ea744a7f5c778382874390d69a89060b360d118d27f57ec104ebfe3a0`、C++ `ca917c3e188a53315fd38b1a39a180fb01d857d10611432f95c2d1a0263c5f3a`。使用 run-01 副本內 ELF parser，並假設輸入與 parser 沒有遭惡意替換或並行改變。

兩種模式唯一差異均為 A968 section：原 14 bytes `17150020034595563335a0008280` 無 relocation；PIC 為 `17050000034505003335a0008280`，offset 0 PCREL_HI20 指向 hidden undefined `state_byte`、offset 4 PCREL_LO12_I 指向同 section 的 HI 標籤。檢查 leaf 唯一全域函式定義、section、三個實際 caller 的 JAL 指令與 relocation，以及 leaf 無其他 relocation（包含 relax/GOT）。逐項比較所有非空 alloc section 的 bytes（NOBITS 比較大小而非檔案內容）、size、type、flags 及正規化 relocation，只有上述完整精確差異獲允許；任何其他差異列於 JSON 並失敗。mutation 於記憶體中的 ELF 模型進行，驗證指定原因；不更改物件。這不是全部 symbol 或全部 ELF metadata 的比較，不證明最終連結、可刷寫性或執行結果。
