# 0x14062 entry dataflow — turn 57

純離線靜態證據；範圍是 `[0x14062,0x14098)`，並核對其前置 frame `[0x14056,0x14062)`。`0x14098` 是 JAL 後的續點，不包含在模型內。並非直線區間：`candidate.c` 明確表示分支出口，不推測 `0x140a6`、`0x140ba` 的後續控制流，也不執行呼叫或聲稱完整函式等價。

## 位元與資料流

檔案 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 映射假設：檔案 offset 0 對應 PC `0x8000`；SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`check.py` 從實際 BIN 取 bytes、驗證整檔與入口 byte，再獨立按 RISC-V B/J immediate 位元解出來源、比較暫存器與目的地；不依賴 C 候選輸出。其餘指令以完整原始 bytes 鎖定，語意依下表人工解讀，並非通用反組譯器。

| PC | 靜態解讀 |
|---|---|
| 14062 | a5=0x55 |
| 14066/68/6a | s1=a0, s0=a2, s2=a3 |
| 1406c | beq a1,a5 → 1408e |
| 14070 | bltu a5,a1 → 140a6 |
| 14074 | a5=0x45 |
| 14078 | beq a1,a5 → 1408e |
| 1407c | bltu a1,a5 → 140ba |
| 14080/84/88 | a5=(a1-0x52)&0xff; a4=1 |
| 1408a | bltu a4,a5 → 140ba |
| 1408e/90/92 | a3=s2, a2=s0, a0=s1 |
| 14094 | jal ra,0x9c4a; link/續點 0x14098 |

在 RV32 無號完整暫存器輸入下，轉交 `0x9c4a` 的條件恰為 `a1` 等於 0x45、0x52、0x53、0x55；大於 0x55 先退出到 0x140a6，其他到 0x140ba。不能據此把 0x140a6 後續的任何命令納入此模型。`a1` 在轉交前不改；a0/a2/a3 分別恢復為入口值。外呼返回值、callee 副作用、被呼叫後控制流均未知。

## Frame、slot 與假設

入口 `0x14056` 先將 sp 減 192，接著在新 sp 的 +184/+180/+176/+188/+172 分別保存舊 s0/s1/s2/ra/s3，均為 word store；本區間未見其他記憶體存取或 slot 的讀寫。這些位置是 stack frame slot，並非全域 callback slot。參考 `src/native/receive/ota_epilogue_14098.inc`：其靜態文字在 0x14098 起讀回 ra/s0/s1/s2/s3 並加回 192；此參考不證明其他出口一定抵達 epilogue。假設前置 fragment 從正常入口執行、stack 有效、RV32 寬度/小端及 RVC 解碼成立；未證明呼叫者 ABI、記憶體別名、傳輸格式、callee 行為或實機結果。`src/native/receive/ota_entry_14056.inc` 的雜湊亦鎖定，作為 source 對照，並非獨立 BIN 證據。

## 驗證

以索引的 Python 執行以下兩次（均應輸出 `local_checks: true`, `passed: false` 並 exit 1）：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-14062-entry-dataflow-turn57/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O experiments/v4160-14062-entry-dataflow-turn57/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-14062-entry-dataflow-turn57/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O experiments/v4160-14062-entry-dataflow-turn57/test_check.py
```
測試應成功退出 0。

精確身分檢查與純解碼分開：身分負控制對入口副本的 528 位逐位翻轉，確認全部拒絕；解碼負控制對 5 個 branch 和 1 個 JAL 的各 32 位逐位翻轉，共 192 次，實際呼叫解碼器並確認原 PC 的原始解碼欄位不再相同或解碼器報錯。這涵蓋所有編碼 immediate 位、branch rs1/rs2/funct3、JAL rd 和 opcode/type 位。報告分別列出次數；不修改真 BIN。另對候選複本刪除一個 `else` 確認拒絕。候選完整內容 SHA-256 鎖定，因此任何內容／結構改動均拒絕，而非聲稱語意等價判定。全域 `passed` 永遠 false、退出 1，即使局部檢查成功；沒有編譯、執行或模擬 ISA、呼叫硬體或修改既有 src。
