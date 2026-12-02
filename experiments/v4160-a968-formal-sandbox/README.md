# A968 正規來源整合：未完成的隔離嘗試

**結果：未整合、不可刷寫。** 本目錄只進行離線編譯與物件檢查；未執行韌體、模擬器或硬體，未提交或推送。原工作區的 `src/`、`scripts/` 與既有實驗未修改。

## 重播

在工作區根目錄執行，選擇本實驗下不存在的單層目錄名稱：

```powershell
python -B experiments/v4160-a968-formal-sandbox/scripts/replay.py run-NEW
```

需要現有 `v4160-a968-provenance-integration/tree` 作為依賴**路徑清單**、`v4160-a968-derived-provenance/prototype.py`、當前工作樹所有對應輸入，及腳本指定的 Windows Android NDK。複製內容取自當前工作樹而非舊 tree；完整 `src` 和 `scripts` 也取自當前工作樹。`input-sha256.json` 記錄初始副本，不是外部認證，也不涵蓋事後複製的 prototype、編譯器及其資源；不防執行期間的並行修改。腳本保留失敗結果，不覆寫既有 run。

新版重播前五階段任何非零立即停止並保留該階段 JSON receipt；第六階段必須非零且以原 verifier 的精確 `ValueError: Source hash: src/native/receive/state_leaf_reads.c` 結束，其他失敗或成功均拒絕。負例使用獨立 `negative-tree/`，不改 `tree/`；完成後第七階段重新 audit prototype，第八階段以原 verifier 的 `--replay` 讀取第四階段 stdout 指向的 `verification.json`，檢查退出碼及預期 JSON（含比較數）。第四階段 receipt 缺失或輸出無效即停止。輸出目錄必須全新，既有目錄不覆蓋。可用 `python -B experiments/v4160-a968-formal-sandbox/scripts/test_replay.py` 執行故障注入及覆蓋保護測試。

`run-review-normal` 與 `run-review-optimized` 分別以正常 Python 和 `python -O -B` 在全新子目錄執行新版重播，前五階段及重新 audit 通過，第六階段出現預期 hash mismatch。這些仍是**非整合版**基線與負例，不是整合成功或韌體驗證。

`run-independent-replay-normal` 和 `run-independent-replay-optimized` 是本次全新正常及 `-O` 實跑：第八階段皆通過 250 項比較。原 verifier 的 `--replay` 是唯讀：重驗 metadata、build inventory 和既有物件 audit，對照 receipt 結果；**不重新編譯**，也不重跑 legacy reference tests、連結或執行韌體，不能證明負例已整合。

## run-02 實測（舊版，負例會改動其 tree）

- `01-metadata.json`：未修改基線，173 個檔案、125 個 native units，通過。
- `02-derived.json`、`03-derived-audit.json`：在副本執行既有經審查 prototype 的 C/C++ 真實編譯及 audit，通過；完整原始來源、manifest、verifier、derived、facts 和原來源 receipt 在 `tree/experiments/v4160-a968-derived-provenance/attempt/`。原來源 hash `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`；derived 只移除精確唯一 A968 區段，不是原始來源。原始和 derived 的 verifier facts 經 prototype 的 scoped delta 檢查；這不等同完整 ELF 或韌體等價。
- `04-full-baseline.json`：**未整合基線**完整 curated validator 250 次 C/C++ 物件比較通過；不是整合後結果。
- `05-aggregate-baseline.json`：**未整合基線** compact-map aggregate C/C++ 均通過，各 140 objects、7 remaining undefined；不是整合後結果，也不證明原座標或 relocation 語義。
- `06-integrated-validator-attempt.json`：僅在副本把 derived 寫入 curated，保留原 manifest 和 verifier；validator 在 `Source hash: src/native/receive/state_leaf_reads.c` 拒絕，exit 1。這是負例及真實整合嘗試，並非已實作衍生 schema。run-01 是未包含最後兩階段的早期執行。

## 停止點與未完成事項

現有 metadata 同時 pin 原來源及 curated，直接替換必遭拒；即使改 hash，仍需精確證明 derived 與原文之間的唯一轉換，並保留原始 45-region 證據。既有 object 比較不可放寬。正式完成需要安全的 derived-origin schema 與負例、獨立純 C leaf 和唯一 PIC profile、更新 generator 的精確 inventory 預期、真正生成 build manifest 和其 pin、以受控差分建立 aggregate object/unresolved expected，再實跑整合後 validator、C/C++ aggregate 和 compact/link guard。上述均**未完成**；既有其他實驗的 compact/link 證據不能冒稱本次整合可沿用。基於尚未證明整個變更鏈的 integrity，在此停止，沒有更新 pin 或偽造結果。
