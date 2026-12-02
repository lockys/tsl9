# V4.1.60：D472 純 C 整合接縫（有界靜態分析）

這是待複審的靜態分析，不是正式來源修改或完整映像驗收。BIN 的位址解讀依賴既有線性映射假設；不執行、模擬或燒錄目標。

## 已知候選與介面

`experiments/v4160-d472-pic-pure-c-turn7/leaf.c` 的純 C 函式讀取 `extern volatile const uint16_t witness` 並回傳 `uint32_t`。既有離線實驗在 C11、C++17、`-fpic`、`-mno-relax`、`-Oz` 及 `witness = 0x2000bf62` 的人工連結條件下，於 `0xd472` 得到 10 bytes `17f5ff1f035505af8280`，與固定參考窗口相同。這不是 formal RAM symbol 或 C object 存在性的證據；完整驗證結果仍是 `passed: false`。參見該實驗 README。

正式 owner `src/native/receive/state_leaf_reads.c` 的 `tsl9_state_leaf_entry_d472` 是 register-port 寫法，標記 `void`、`noreturn` 並手動輸出 `ret`；不能把此宣告直接當成一般 C 函式契約。`src/source-build-manifest.json` 把整個 `state_leaf_reads.c` 配給 `queue-consumer-a0-a5` profile：固定 x1–x9、x16–x31，不含 `-fpic`。獨立候選的 PIC 結果不能直接推及這組設定，也不能只因數值相同就認定 linker witness 具有有效的型別、生命週期或所有權。進行中的 `experiments/v4160-d472-formal-profile-feasibility/README.md` 初步記錄：此孤立候選使用 formal profile 而未追加 PIC 時，C11、C++17 均產生 `37c50020035525f68280`，不同於參考 bytes；這不是整個 formal translation unit 或整圖的結果，也不能證明其他純 C 寫法必然失敗。該實驗目前未驗證 ET_REL relocation，仍待獨立複審。

## 呼叫與共享位址

* `src/native/receive/state_events.c` 的 `tsl9_events_13a50` 在呼叫前將原 a0 存至 `39(sp)`，以 `tsl9_events_external_d472` 呼叫；`src/compact-layout.json` 將其 alias 至正式 entry。其續段使用回傳 a0 的低位與右移結果。
* `src/native/receive/ota_dispatch_146ac.inc` 使用另一符號 `tsl9_dispatch21_leaf_d472`，呼叫後將 a0 的不同位元放入既有 stack 欄位。`scripts/source-ota-epilogue.py` 的獨立檢查以 `--defsym` 絕對位址定義該符號；`src/compact-layout.json` 只列前一 alias，故 dispatcher 符號在正式整合中的定義與 relocation 解析仍未證明。
* `experiments/v4160-d472-static-provenance-turn8/README.md` 記錄參考窗口中 `0x13a54` 和 `0x146c2` 的直接 JAL，以及 `0xd472` 的 LHU／返回。這些是有界靜態觀察，不排除間接呼叫或其他映射。對 `0xd472–0xd47b` 的 leaf 指令，在成功讀取並返回的條件下只寫入 a0；caller 的 JAL 另外寫入 ra，分別為 `0x13a58` 和 `0x146c6`。一般 C ABI 所允許的 caller-saved 破壞不一定符合續段需要。
* 同一靜態分析將 `0xd412` 的 LHU 與 `0xd41e` 的 SH 解析到名義地址 `0x2000bf62`；對應重建意圖見 `src/native/receive/record_field_transitions.c`。這提供共享存取線索，不證明地址可讀、已初始化或屬於有效的 `uint16_t` 物件。

## 整合前必須驗證

1. 完成並獨立複審 formal profile 隔離實驗，清楚區分有無額外 PIC 選項，核對 C/C++ symbol、section、relocation 及原址連結 bytes；另探索其他純 C 寫法。
2. 在不覆蓋其他 owner、alias 和既有未提交工作的前提下，核對兩個已知 caller 的 register／stack 依賴與連結身分；靜態掃描不能宣稱 caller 完整。
3. 證明 RAM 物件來源、對齊、存取及生命週期，不能把人工絕對 linker 定義當正式 provenance。缺乏證據時保持未完成。
4. 進行獨立審查及局部負例，最後仍需整個正式純 C 映像的 76,800-byte 逐 byte 驗收；局部 10-byte 相符不是全圖相符。
