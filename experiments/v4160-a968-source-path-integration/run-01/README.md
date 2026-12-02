# 隔離 metadata 整合實驗 — incomplete

此 run 複製旁邊原 baseline `tree/`；未改動 baseline。只在副本的真實 `scripts/verify-curated-source.py` 的 `metadata()` 加入 A968 專用分支，並把該 curated source 替換成 derived；原 manifest record、原 unit、原始 evidence 仍不變。其餘 record 原逐項 guard 原樣保留。限定唯一 destination 和 unit，且兩個 record 必須完全等於固定 schema 的原記錄；原 origin 位於副本內、受原 hash 約束。derived 與 curated 由固定 hash 的已審 schema verifier 檢查：固定 original 和 derived hash、完整精確且唯一 replacement、marker、固定 receipt，並重新編譯 C11/C++17 的 original/derived/curated，對照固定 receipt 的完整選定 facts 與 delta。這些 facts 並不等於完整 ELF 或硬體行為證明。

`metadata(mode='full')`（預設及非 replay CLI）仍真實重新編譯 original／derived／curated 各 C11 和 C++17；即使不指定 `--tool-dir`，source-metadata 也會呼叫 policy 固定的 compiler。`--replay` 明確使用 `metadata(mode='replay')`，只執行 immutable source/schema 與 provenance guard，不重新編譯；隨後沿用原有 retained object inventory、object audit 與 receipt equality 比較。這不是新鮮編譯證明，且 replay 不接受 `--tool-dir` 或 `--build-root`。

實作依賴 repo 內 `experiments/v4160-a968-derived-schema/verify.py`（固定 SHA-256）及其固定的原 manifest、prototype、receipt、verifier、ELF parser、Windows NDK clang。這不是獨立封裝；policy 檔不存在或變動即 fail closed。schema 不能自行更新信任根。這些 hash 為本地一致性約束，不是簽章。

在 repo 根目錄執行：

```
python -B experiments/v4160-a968-source-path-integration/run-01/test_metadata.py
python -B -O experiments/v4160-a968-source-path-integration/run-01/test_metadata.py
```

modified verifier 先將 sandbox manifest 的原始 bytes 與程式碼內獨立 SHA-256 常數比對，通過後才嚴格解析 JSON（包含巢狀重複 key 和非標準數值的拒絕）。A968 destination 在讀取前亦與普通 record 一樣檢查 resolve 後位於 `src`。pin 不由 manifest 自行核准；更新 manifest 必須另外審核並更新程式碼常數。

兩者均通過：compiler mock 在 replay 下禁止呼叫；CLI replay 測試的 `inventory` 和 `audit` **均為 mock**，只測試 dispatch、receipt 比較及不相等拒絕，不能證明真實 retained object inventory 或 audit。此 sandbox 沒有可直接 replay 的 retained object fixture，因此沒有非 mock object audit replay 測試。`--build-root` 缺少 `--tool-dir` 時，測試確認在 metadata 和任何 compiler 呼叫之前拒絕；full 模式實際呼叫六次 compiler，逐一確認三種來源與兩種語言。真實 modified metadata 驗證 173 records / 125 units，測試逐項精確比對 ValueError 與原因；original、derived、curated、schema 變異、重複 schema key 和額外欄位均拒絕。普通 `init_mask` 的 origin、curated 和兩個 manifest hash 同步變異仍被 manifest pin 拒絕。重複 manifest key 首先被 pin 拒絕；測試僅在記憶體中臨時改 pin 以獨立測試巢狀 strict JSON 拒絕，不改正式程式的信任根。A968 destination 指向 src 外相同內容仍拒絕；本機 Windows 無權建立 symlink，因此測試安全地模擬該 destination 的 `Path.resolve` 結果，而非聲稱測試了真實 symlink。測試在 run 內暫存副本執行並清理；這只驗證列出的變異，不代表所有可能變異已測試。

**Incomplete**：沒有新增 PIC leaf/build profile、重新生成 build manifest、pin/inventory/unresolved、整體 object comparisons 或 aggregate；一般 build 流程不應視為已整合或可用。沒有執行韌體、模擬器或硬體，不可刷寫。
