# A968 provenance integration — stopped at object-evidence boundary

**未完成正式整合；不可刷寫。** 沒有修改原 `src`、既有實驗，沒有提交、推送、執行韌體或操作硬體。`baseline-src/` 和 `tree/src/` 均是開始時 275 個實際檔案的完整副本（包括未追蹤檔案）；`snapshot.json` 記錄 SHA-256。複製時另外保留 scripts 與 manifest 所列來源、evidence、receipt 及固定 ELF parser；這些副本和工具鏈不是外部認證。初次建立時 evidence 複製步驟因可選欄位缺失中斷，後來完成；清單的 missing_evidence 為空。

原始 curated manifest metadata 與 source-build-support metadata 在 `tree/` 中均通過。結束時重算完整 src 清單和雜湊，原 src、tree/src 均與 baseline 一致。這些 baseline provenance 證據及目前的 `snapshot.json` 只能識別和比較當時記錄的檔案，並非檔案歷史來源的獨立證明。尚未更改 manifest 或 pin，也沒有生成或冒充 source-build-manifest、未執行完整 source verification 或 aggregate。既有 isolated link/image 成功不等同本次 provenance integration 成功。

## 精確阻礙

`state-leaf-reads` 原 origin 為 `experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c`，SHA-256 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`；原 origin 與 curated 相同。把 A968 區段從 curated 移出可用精確 replacement 記錄，但 origin 不變時，`verify-curated-source.py` 的 `audit()` 對每個 unit/mode 強制 `pair[0] == pair[1]`，錯誤為 `Function code/allocation/relocations differ after source organization: state-leaf-reads/c`（C++ 亦相同）。不能只調整 source hashes、scope、profile 或 build pin 就聲稱通過。

`object-review-expanded-final-20261118/result.json` 使用原 `flags()` 和固定 ELF reader 的 verifier `facts()` 比較 C11、C++17 物件：兩者均由 45 個 function symbols 變為 44 個，移除 `tsl9_state_leaf_entry_a968`；但這並非唯一物件差異。原物件 undefined set 為空，split 新增 undefined `tsl9_state_leaf_entry_a968`，供 `.text.tsl9_state_leaf_entry_b082` 偏移 4、type 17、addend 0 的 relocation 使用。非空 allocated sections 移除 `.text.tsl9_state_leaf_entry_a968` 的 14 bytes（總計 472 → 458）；結果含 section digest。以 owner、offset、type、addend、symbol 正規化為多重集合後 relocation 無差異；44 個共同 function 的 verifier facts 也無差異。這些 facts 不包含 symbol 綁定目標是否 undefined，因此 relocation 相同不表示整個物件相同。完整差異列於結果，不是完整 audit 或完整固件證明。試驗並未修改副本 manifest。`object-check/` 是首次重播因 parser 類別名稱錯誤而中斷，仍留有 `state_leaf_reads.split.c`，並非空目錄；後續使用新的 `object-check-02/`，未覆寫。

最小下一步：定義可審計的 **衍生 origin** 與 scoped receipt：明確記錄從原 45-region translation unit 以唯一 replacement 去除 A968，逐項檢查剩餘 44-region 的 bytes/relocations 不變，同時保留原 origin hash 和 45-region receipt；以衍生 origin 與 curated 剩餘 unit 做現有 exact guard。PIC leaf 的 origin 可引用既有 `experiments/v4160-a968-pic-split/leaf.c`，但必須標示為實驗性 C 重建，不是原始逆向來源；其原位 bytes、relocations、link 證據應分開記錄。這是可能的設計方向，尚未證明現有 receipt schema 足以承載或完成實作；不可把衍生 origin 當作原始證據，也不可放鬆整體 equality 或上游 checksum。

其後才應新增獨立 PIC profile、由 `flags()` 正規化生成 build manifest、以隔離 aggregate 已 pin 基準限制單一遷移差異、更新 inventory/object/unresolved contracts、執行負例與 C/C++ 重建和可重現性檢查。本工作未宣稱上述步驟完成。

## 重播局部物件比較

從 repository 根目錄，用本機已記錄的 Android NDK clang，輸出名稱必須不存在：

```
python -B experiments/v4160-a968-provenance-integration/reproduce.py object-check-NEW
```

腳本先在複製樹執行原 metadata guard，接著在新輸出目錄產生拆分單元、C/C++ objects 及結果。undefined 與 allocated sections 使用 verifier 的 ELF facts，relocations 比較保留重複項但不依賴順序，共同 function facts 按名稱比較。它不執行 object；工作樹與工具鏈須於操作期間保持不變。
