# B0B0 provider closure：17 批之後

**INCOMPLETE_FAIL_CLOSED**。離線、靜態編譯及連結；沒有網路、Git、安裝、執行或模擬 target，也沒有改動既有實驗或正式 source。所有 strict final links 實際失敗；入口即使重播完全一致也回傳 **1**。

## 範圍和結果

前一實驗從 prior **14** 個 undefined 開始，依序加入 **17 個彼此不同的 formal-source manifest native unit**，得到 **66** 個 unresolved、曾新增名稱聯集 **73**。**17 是前一實驗選取的範圍，不是全 firmware 的 provider 數量，也不是所有可能組合。** 這裡先完整重播並逐欄比較其 pinned evidence，再加以下兩個整個真實 unit：

| 累計輸入 | 解決的原 undefined | 新增 | 剩餘 |
|---|---|---|---:|
| 前一實驗 17 個之後 | — | — | 66 |
| `src/native/receive/queue_small_providers.c` | `tsl9_queue_clear_820c` | 無 | 65 |
| `src/native/receive/state_output_dependencies.c` | `tsl9_rom_dependency_external_10816`, `tsl9_rom_dependency_external_b6ea`, `tsl9_rom_dependency_external_d05c` | `tsl9_callback_flow_entry_1061c` | 63 |

C11 和 C++17 均相同。這兩批合計使 unresolved **66 → 63**；曾新增名稱聯集 **73 → 74**，不是最終 undefined 數。各階段 strict 的完整名稱和 input RELA 位址見 `evidence.json`。`destination` 仍是實驗 leaf 的 unresolved，並非聲稱已找到真實 RAM provider；三個 pool 名仍未解決。沒有 ABS 假 provider、stub、alias、GC 或忽略 undefined。

本實驗的 partial link 解決同名符號，不證 ABI、原始佈局、執行行為或新 provider 與 BIN 的逐 byte 等價，更不證 firmware 全局閉合。前一實驗的 BIN 驗證只覆蓋 B0B0 及所選 BD46/F030 子圖；新加入 unit 不擴大這一主張。

## 重播方法與可檢查資料

- `run.py` 以字面 SHA-256 驗證 `verify.py` 後，對同一份 bytes `compile`/`exec`；直接執行 `verify.py` 不提供相同入口保證。`verify.py` 固定前一實驗 verifier、evidence、pins、scan-pins 的字面 hash、兩個新 source 的字面 hash及本 evidence hash。`pins.json` 是前一實驗 pins 的 byte-for-byte 副本，供其原有 subprocess guard 使用；其中 `verify` 欄指**前一** verifier。這些都是本地快照而非外部信任根。
- 載入經 hash 核對的前一 verifier，對三個唯一的固定字串插入觀測 hook，在記憶體中執行；原有結果完整比較前一 evidence，原有檢查不被跳過。其 preflight 依然固定 BIN、spec、兩個 manifest、ELF parser、clang、LLD、`stdint.h`、candidate 與 **173 個 source 掃描檔**；新 source 也逐次核對本實驗字面 hash、manifest 成員及 manifest hash。原實驗工具固定路徑與工具 hash 見其 verifier / README；本目錄沒有保存本機絕對路徑。臨時檔寫在本目錄，並在 subprocess 前後重檢快照與相關 object。
- 每種語言對 baseline、前 17 批以及新 2 批各做一次 `ld.lld --no-relax --error-limit=0` strict link，總計 **20 次／模式**。驗證 exit 精確為 1、stdout 空、完整診斷格式與 symbol set；僅記錄 exit、符號，不保存原始 stderr 或 source 原文。完整 prior 階段 undefined 個數依序為 `14, 17, 17, 22, 24, 23, 22, 33, 32, 36, 40, 39, 38, 41, 38, 35, 39, 66`，新階段為 `65, 63`。
- 新批次使用 manifest 原始語言 profile 和 flags，將完整 provider object 做 cumulative `-r --no-relax`；記錄依 object／symbol-table index 的 section definitions、binding、type、size，以及按原始 object、section 和 RELA entry 的 undefined relocation 序列。`strict.input_relocations` 對所有當前 unresolved 保留原始輸入 object 的來源；offset 是輸入 ET_REL 的 offset，**不是 BIN 位址或合併後 offset**。prior 17 批完整 definition records、flags、input hashes 和 relocation 序列保留於前一 pinned evidence，並被全量重播比較。
- 每個新增 unit 都將該**真實編譯 object 重複輸入**，檢查 duplicate 診斷恰等於其 strong definition 名稱；分別為 2、5 個。各做一次**真實缺失 negative**：不輸入該 unit，從其前置所有原始 object 重建 partial link，再 strict link，分別還原 66、65 個 undefined 和完整診斷。這些是負面控制，不代表不同真實 provider 之間觀察到 duplicate。前一實驗的 duplicate/missing controls 也在完整重播中執行。
- 快照檢查、臨時副本與 subprocess 前後檢查並非原子隔離；不能排除同時修改還原、工具依賴或環境被替換等 TOCTOU。不是抵抗本機有寫入權攻擊者的信任根。固定 Windows NDK 工具位置、Python、環境、timeout 等限制沿用前一實驗。

## 重播與測試

```text
python -I -B -X utf8 experiments/v4160-b0b0-providers-closure-next/test_verify.py
python -I -B -O -X utf8 experiments/v4160-b0b0-providers-closure-next/test_verify.py
python -I -B -X utf8 experiments/v4160-b0b0-providers-closure-next/run.py
python -I -B -O -X utf8 experiments/v4160-b0b0-providers-closure-next/run.py
```

實測兩種 Python 模式各 6 項測試通過、exit 0；兩種入口均印出 `INCOMPLETE_FAIL_CLOSED: replay matched; strict links failed`、exit 1。`-O` 只影響 Python，不改 C/C++ compiler flags。測試包含快照計數與 negative 結果、選定本層與前層輸入／工具 missing 和 changed 時零 subprocess、未驗證程式碼拒絕載入、object mutation、診斷異常和遮蔽；不是對每條 preflight 路徑再次做窮舉 mutation 測試。前一實驗自身的測試覆蓋詳見其 README，本次重播其 verifier，不將其測試 runner 當成已再次執行。沒有保存 linker 原始 stderr。
