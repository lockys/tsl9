# R50：8CFA 報文組裝與排隊的獨立查核

本目錄僅保存離線靜態、交叉編譯與 ELF 證據。沒有執行或模擬原 BIN／重建目標，沒有網路、硬體或傳輸操作。完整本體為 `[8CFA,8E12)`，96 指令、280 bytes；82C8 僅核對原始 bytes、邊界與單一直接呼叫 metadata，深層 selector 語義由另一 worker 負責。

## 已確認的來源與 coverage 修正

[靜態收據](static-evidence.json) 綁定 Runtime SHA `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`、base8000，以及 canonical SHA `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。本 worker 再執行 bounded `pDj 280 @ 0x8cfa`，逐筆核對 addr／size／bytes／opcode 與實際 BIN 範圍。

直接完整解析固定 canonical 得到 **96 筆 unique records、零缺漏、零觀察欄位差異**；8D08 的 bytes 是 `4ac8`，8D0A..8D2A 的 13 筆也都存在。早期主方比較報告記載 83 筆／缺 13 筆，不符完整檔案。已保留其 [原樣快照](diagnostic-canonical-comparison.json)、本 worker 首次照此預期而失敗的 [checker](diagnostic-static-preimage.py) 與 [實際 exit1 診斷](diagnostic-coverage-failure.json)。目前 [checker](audit_static.py) 的完整 96 筆比對通過；共享 canonical 未改，原 native code 也未因這項證據修正而改。主方比較 producer 的根本原因尚非本 worker 所知。

## 已確認的控制流與 frame

- 8CFA..8CFE 以 unsigned 比較原始 32 位 `a3`：大於 1039 直接到 8E10 RET，不建立 frame，不讀 queue／ROM，`a0` 保留輸入原值。
- 正常路徑建立 32-byte frame，保存 s0@24、s1@20、s2@16、s3@12、ra@28。輸入分別保留為 s2=a0、s3=a1、s1=a2、s0=a3；不能在存入之前先截位重寫。
- 8D0E 讀 `LHU GP+158`，以零擴展 halfword 比完整原始 a0，且排除 65534。符合時 8D2A fresh 載入 ROM4013C，a1=GP136，8D32 呼叫；只有完整返回 a0=1 才選 index0。
- 未選第一筆則 8D3A fresh `LHU GP+162`，同樣與完整 s2 比較並排除 65534。8D4E 再 fresh 載入 ROM4013C，a0=s2、a1=GP136，8D58 呼叫；完整 a0=1 才選 index1。其他呼叫參數沒有額外正規化；若第一個 provider 曾執行，其 caller-saved register 效果不應捏造為初始值。
- 未選到任何筆時 restore／RET，返回當時 live a0：可能是原輸入，也可能是最後一次 provider 原始返回。原碼沒有統一失敗碼、額外 invalid-handle gate 或成功宣告。

## 已確認的 queue 與報文

8D7A／8D7E 為 I 型 PC pair，計算原位址 `2000B18C`；重建應共用既有 `__tsl9_ble_state`、addend0，不建立猜測 struct／新 allocation。`slot=base+index*1062`，`frame=slot+6`。

| 位點 | 實際寫入／計算 |
| --- | --- |
| 8D82..8D90 | 組出 `0x7F55`，先 SH 到 frame+0，小端 bytes `55 7F` |
| 8D94 | SB 長度低8到 frame+4 |
| 8D9E | SB 長度高8到 frame+3 |
| 8DA4 | SB 原始 s3 的低8到 frame+2 |
| 8DA8 | checksum 起值 `(lengthLow+lengthHigh+s3)&255` |
| 8DAE..8DB4 | a1 是 32 位遞增計數器；另把 low16(a1) 零擴展到 a0，再 unsigned 比 s0 |
| 8DF6..8E0A | fresh LBU `[s1+完整a1]`，寫 frame+5+完整a1，累加 checksum 後 `&255` |
| 8DBA | checksum 寫 frame+5+length |
| 8DD6 | SH low16(length+6) 到 slot+2 |
| 8DDA | 接著 SH0 到 slot+4 |

因此 header 的位元組排列為 `55 7F type lengthHigh lengthLow`，後接 payload 與 checksum。原函式不寫 slot+0..1。原 guard 下最多寫 1045-byte frame，最後 byte 位於 slot+1050；這是本函式的寫入上界，**不證明真實配置容量、consumer ownership 或並行安全**。不能把 a1 的加法／指標加法全改成 uint16，雖然接受長度 0..1039 的正常迴圈不會達到 halfword wrap。

原碼呼叫前後依賴 s0..s3 的 ABI 保存；原始 pointer 的有效性、內容在呼叫期間是否被修改、GP136 extent 與 query retention 均未知。沒有補零、clamp、allocation 或同步策略的證據。

## 已確認的尾呼叫與尚未確認事項

metadata 完成後，8DDE..8DE2 計算 GP156+index*4；8DE4 restore s0；8DEA fresh 載入 ROM40050；**之後** 8DEE 才 LBU task byte 到 a0。a1=1，a2 仍是 task byte 位址。8DF2 restore SP，8DF4 JR t1 尾呼叫，返回值沿用 opaque provider 的實際 a0；不能宣稱 over-air 傳送或實體成功。

本機 cached 官方候選 SDK 的 ROM316 prototype 為 `uint16_t GATTServApp_ReadCharCfg(uint16_t, gattCharCfg_t*)`，ROM80 prototype 為 `bStatus_t tmos_set_event(tmosTaskID,tmosEvents)`，只作條件式對照。**resident ROM 身分、ABI、回傳範圍、GP136 buffer layout、callback retention 與時間語義沒有實板證明**。原指令仍比較完整 a0，不能因候選 prototype 改成只比較 low16。

原始 queue RAM／GP 配置、stack／IRQ budget、最終 linker／BOOT／OTA 與實體傳輸仍未知。本輪不是完整韌體 BIN。API freeze 後已完成獨立 [C/C++ 單元與平台驗證](verification.md)。產品最終 phase 另記 [最後稽核](final-audit.json)，不把 R49 的 279-file producer 改標成 R50 身分。
