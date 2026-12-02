# 90cc 首筆匹配後的有限前綴

`scan_match_prefix.py` 接收 `f058_90b0_scan.execute` 的 `scan-boundary`、完整 32 個測試注入寄存器與該結果的 byte RAM。`handoff` 以掃描結果覆蓋 sp、ra、s0、s1、a0、a4、a5，並設 a3=a0：90c6 載入 a3，90c8 比較相等即抵達 90cc；不等時 9110 的循環指令只改 s0/a5，下一次 90c6 重新載入 a3。測試核對這兩段原始 bytes，並對全部 15 個首匹配位置檢查 a3。其他值由測試提供；這是**手工接合，不是連續 CPU 執行**。掃描本身未提供完整寄存器或逐指令 trace，這裡不聲稱補回其實際狀態。非匹配結果不接受。

原 BIN 固定長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；`code_from_bin` 另逐條比對本範圍 bytes，執行時亦檢查到達的每條指令。以只讀 r2 RV32 反組譯及 `experiments/tsl9-callback-family/src/callback_table.v1.c` 的 90cc/90d8 block 對照：

| PC | bytes | 動作 |
|---|---|---|
| 90cc | b147 | a5=12 |
| 90ce | b307f402 | a5=s0*a5，低 32 位 |
| 90d2 | a697 | a5+=s1，低 32 位 |
| 90d4 | 8847 | a0=word[a5+8] |
| 90d6 | 09c5 | a0=0 則停於 90e0 前 |
| 90d8 | b7070400 | a5=0x40000 |
| 90dc | bc57 | a5=word[0x40068] |
| 90de | 8297 | 間接呼叫前停止，不執行 |

RAM 是複製後的共享 byte 映射，word 小端、地址模 2^32；無對齊或設備模型。存取先記錄，再檢查每 byte，缺失或拒絕時以 `Fault` 保存當前 PC、全部寄存器、RAM、事件及含失敗指令的 trace；這只是在 0x90cc 起的局部快照，掃描階段的事件與 trace 不跨 handoff 傳入。此階段沒有寫操作。payload 及 provider 槽可 alias。非零不代表 provider 有效；不執行 provider，也不宣稱後續效果。

測試從既有掃描模型對接 15 個 slot 的零及非零 payload；以獨立的順序 oracle 比較結果。另測地址/乘法溢位、payload 與 provider 槽 alias，兩次 word 讀取的每 byte 缺失及拒絕、局部 fault 快照和順序；掃描 stack 寫入覆蓋 payload 或 0x40068 後跨 handoff 讀取，兩階段各與獨立 oracle 比較；逐條已到達指令 byte 變造、stride/offset/branch 語義變造（明確驗證結果或 read fault PC），以及 BIN 身分失敗。這些是合成 RAM 和離線模型結果，不是設備觀察，也不證明 source 的整體語義或編譯產物。

```text
cd experiments/v4160-c35a-offline
python -m unittest -v test_scan_match_prefix
python -O -m unittest -v test_scan_match_prefix
```
