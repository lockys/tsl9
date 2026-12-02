# 0x140a6 branch candidate — turn 58

僅離線靜態核對，區間 `[0x140a6,0x140ba)`；假設 RV32、little-endian，BIN offset 0 對應 PC 0x8000。真 BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；window 20 bytes `93 07 80 0a 63 8c f5 06 63 e7 b7 02 93 07 70 05 e3 8c f5 fc`。另外 pin 0x14070 的 `63 eb b7 02`，按 B immediate 位元解為 `bltu a5,a1,0x140a6`；前置 `a5=0x55` 的證據參考 turn57，故契約只接受完整 RV32 unsigned a1 > 0x55，不假設為 byte。

| PC | 位元欄位解碼 | 出口 |
|---|---|---|
| 140a6 | addi x15,x0,168 | — |
| 140aa | beq x11,x15,14122 | a1 == 0xa8 |
| 140ae | bltu x15,x11,140dc | a1 > 0xa8 |
| 140b2 | addi x15,x0,87 | — |
| 140b6 | beq x11,x15,1408e | a1 == 0x57 |
| 140ba | 區間外 fallthrough | 其他契約內值 |

這個 window 無 JAL、load 或外呼；`0x1408e` 等出口的後續、任何外呼、記憶體與副作用均未知。候選只表示出口，不表示暫存器完整狀態、執行環境或完整函式等價。契約外值回傳獨立 sentinel，並非 target 行為。未證明映射或其他入口的可達性。

`check.py` 以實際 BIN 全檔 hash 和 window pin 校驗身分，另以欄位算法解 ADDI/B，不是一般反組譯器；不對不在範圍的 JAL/load 宣稱解碼。身分負控制和解碼負控制分離：各逐位翻轉 window 副本 160 次，後者真正調用 decoder 比對欄位或拒絕不支援編碼；不修改 BIN。C guard 是嚴格 byte hash 白名單，並先拒絕反斜線、`??` 和 CR，保守避開 phase 1/2 拼行及 trigraph 解析陷阱，不聲稱是完整 C parser 或一般語意驗證。5 個實際 in-memory mutations 包含條件、出口和拼行攻擊；測試也關閉各 guard 以確認負控制失敗。

對 BIN、舊 source、候選分別嘗試前後 hash snapshot；核對失敗也在 finally 嘗試所有後置 hash。讀取失敗以 null 和錯誤記錄，任何錯誤或前後差異均令 local_checks 為 false。只證明核對時間點的指定檔案相同，不是全工作樹、過程中瞬時變化或其他檔案不變的證明。每個 local pass 僅表示所列有限核對；全域始終 `passed: false`、退出 1。

以索引 Python 執行，下列 check 應退出 1，test 應退出 0：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-140a6-branch-candidate-turn58/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O experiments/v4160-140a6-branch-candidate-turn58/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-140a6-branch-candidate-turn58/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O experiments/v4160-140a6-branch-candidate-turn58/test_check.py
```

沒有編譯或執行 C、模擬 ISA、執行 target 或操作硬體。
