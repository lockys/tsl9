# R26 獨立審查：freestanding feedback closure

選定範圍 0x9432 / 0x93EE / 0x9388 / 0x93CC 沒有未解的契約反例。審查限定固定 V4.1.00 caller 指令與重建 C/C++，未證明完整原硬體可啟動、OTA 可刷入或時序正確。

## 原始證據與受測版本

- [靜態契約](contract.md) 與 [原始指令證據](feedback-evidence.json)：118 條 fresh r2 指令的 bytes/opcode/address 均與 canonical 及固定 Runtime 原檔一致，五個區段分別 SHA-256。
- 最終 DA C source SHA-256：2bd619f777ee8beab0cf674e293a54dacb8333fa0c3699b954e8ca9fd7cc2cd2。
- 最終 DA header SHA-256：b95d4eb4c6732d549f9038364ba58598aab964765b01f1cfb8c383a916d5ca42。
- [實際執行收據](final-receipts.json) 保留編譯器路徑/hash、source/header/test/verifier hash、執行檔/object hash、test stdout hash 與最終 16 項檔案身份核對。

## 獨立測試

[測試原始碼](test_feedback.c) 只與 dnd_actions.c 一同編譯，不連結 CR/GH 模型做 oracle；[執行腳本](verify.ps1) 的 /W4 /WX /Od、C11 與 C++17 各 5 groups / 861 checks / 0 failures。

涵蓋 raw32 0/1/2/19/20/255/256/65536/0xFFFFFFFF、large low16、配置長度、未寫尾部、直接 allocator MUL wrap、NULL 與 partial allocation、partial ROM104 參數、start OR 最小消費位元、兩次 byte-load 的順序、MMIO 16 位寬與 unknown-bit 傳播、allocation callback 後 live config pointer。

HALT/TRANSFER prefix 檢查先驗證由原指令明列的 23-site 成功效果序列，再對每個 effect 各注入 HALT 與 TRANSFER，核對其前綴與全部 RAM/known bytes、停止 VA、TRANSFER sticky。測試沒有把未知資料補成已知值。

首次測試編譯有測試本身的 C4389/C4127 warnings-as-errors；只修改測試 unsigned literal 與 API 常數檢查後重跑。未由審查 worker 修改產品原始碼。

## RV32 物件獨立檢查

新鮮執行產品 native verifier 編譯，另由 [獨立唯讀 ELF parser](inspect_native.py) 解析兩個實際物件：

| 模式 | bytes | SHA-256 |
|---|---:|---|
| C | 10280 | e785af412a080d7df978d9c858b32f171e5109ae6a1d892ab7ed084a1ee1025d |
| C++ | 11100 | 4cf25a8311db163e34bfe1604a5f3dbfda413cd3dd1f425dd1ee1403af4675f8 |

均為 ELF32 little-endian RISC-V ET_REL、entry 0、flags 1；C ABI exports 為 da_init / da_recognizes / da_run_pair / da_run；0 undefined symbols、0 writable allocated sections；唯一 relocation 為 offset 7084、type 19，指向模組內已定義的 da_run_pair。沒有連結成 image，沒有產生可刷入 BIN。

## 審查結論與限制

新版 scalar read/write/call 介面保留 partial pointer 先存後判斷、ROM104 argument-known、MMIO bits1..15 的 unknown metadata；舊單純 uint32 介面的資訊不足沒有被隱藏。所核對四個 entry 已不依賴 DA_NATIVE 邊界來提供 feedback body。

本 worker 未審查同輪其他 report / clock / pending helper 的全部邏輯；也未檢查 board 身份、ROM table provider、callback 真正可執行位址、linker/IRQ/RAM layout 或 BLE OTA 封裝。此結論不能擴張成完整韌體或實機驗證。禁止執行原 BIN、emulate 原 BIN、連網與硬體操作的限制全部維持。

