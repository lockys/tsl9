# R51：BOOT reset 與記憶體範圍獨立審查

本 scope 只深查 BOOT `[2BD8,2C6C)` 的 40 指令／148 bytes；Runtime `[183FE,18492)` 只核 reset metadata 與同型控制流，不擴讀 clock、main、ROM 或其他函式。原碼與重建目標均未執行／模擬；沒有網路、硬體、初始化資料或 callback table 內容分析。

[靜態 checker](audit_static.py) 只對兩個固定 code span 做 bounded fresh r2／raw 比較；Runtime 同時逐筆符合不可變 canonical。整個 carrier 的 SHA 僅驗證身分，不輸出資料段。完整來源、40 筆 BOOT 指令與地址推導在 [靜態收據](static-evidence.json)。

## 已確認的 reset 範圍

| 欄位 | BOOT | Runtime |
| --- | --- | --- |
| GP | `20004000` | `20004000` |
| SP | `20010000` | `20010000` |
| data load 原位址 | `3E90` | `1A7E0` |
| data 目的半開範圍 | `[20004000,20004068)`，104B | `[20004000,20004088)`，136B |
| BSS 半開範圍 | `[20004068,200099A0)`，22840B | `[20004088,2000C950)`，35016B |
| vector 原位址／mtvec | `1038`／`103B` | `8038`／`803B` |
| 直接 JALra clock target | `2C78` | `1849E` |
| MEPC main target | `1A52` | `8FE6` |
| JALx0 ROM target | `40000` | `40000` |
| BSS end 至 SP 的數字差 | 26208B | 14000B |

BOOT data 是 26 次 word-copy，BSS 是 5710 次 word-clear；這只是由原始對齊範圍計算的迭代數。兩者 data_end 差 32B、bss_end 差 12208B、BSS 長度差 12176B。**不能把 BOOT 的 bounds 代用為 Runtime 的 linker 設定，也不能把 BSS 至 SP 的差當成可用 stack 容量**。

## 已確認的 BOOT 次序與限制

1. 2BD8 起先 AUIPC／ADDI 初始化 GP，再 SP；在此之前沒有 stack prologue。
2. data 先 unsigned 比較 destination／end，destination≥end 即略過；否則 LW source、SW destination、兩個 pointer 各 +4，再 unsigned 判斷回圈。
3. BSS 先 unsigned 比較 start／end，start≥end 即略過；否則 SW zero、pointer+4，再 unsigned 判斷回圈。原碼不檢查 endpoint 對齊、overflow 或實體記憶體屬性；本次觀察值剛好字對齊。
4. CSR 順序為 BC0=31、804=3、mstatus OR `0x1888`、mtvec=vector|3；接著 JALra clock，寫 MEPC main，再 JALx0 ROM40000。
5. ROM handoff 後的兩個 MRET（2C62、2C66）與 2C6A C.J0 都屬完整 bounded body，不能因直線遇到跳轉而省略。是否及如何從 resident ROM 轉移至它們，這裡沒有執行證據。

這些是靜態位址與指令合約，不證明 reset 實際效果、實體 SRAM／ROM、初始化內容、stack／IRQ budget、clock 速度、BOOT／Runtime 交接或 OTA 接受。沒有讀取 data load 位址內容、BLE callback／lookup table 或 opaque 1A334 內容及個別 SHA。

## C790 重複 origin

原 82E8／82EC PC pair 與既有 14A5E／14A62 PC pair 都計算到 `2000C790`，分別見前輪 bridge 收據與 R39 config 收據，已在本輪靜態 JSON 交叉引用。將 bridge relocation 直接改為既有 `__tsl9_config_records` 可以消除重複 UND 身分；**不需要新增 allocated alias，不代表兩個使用者的 struct／extent／lifetime／ownership 已證明相同**。同一數值位置也不足以證明並行使用安全。

API freeze 後的 [獨立 host 與 native 驗證](verification.md) 已完成；它們不能替代原硬體或最終 firmware 證據。[最後稽核](final-audit.json) 依實際複製收據區分 phase：較早 static／host／unit producer 為 R50 的 284 檔，較晚獨立平台編譯為 R51 的 290 檔，各自保留真實身分。
