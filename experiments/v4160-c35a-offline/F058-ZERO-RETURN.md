# 0xf058 零路徑：合成返回後投影

只讀原 decoded BIN，SHA-256 固定 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，位址減 `0x8000` 為檔案偏移。`code_from_bin` 驗證整檔身分；執行時逐指令比對固定 bytes，包括停止處的 tail。未知或變造指令故障。呼叫端應從此函式取得 code；`execute` 本身接受 code 字典以測試變造。

前一投影停在 `0xf098` 外部 JAL 前。本測試**不執行該 JAL 或任何外部呼叫**：直接注入假設返回後 `0xf09c` 的 32 個 registers 和共享 RAM。無假設 live sp 等於呼叫前 sp，也不假設外部程式保留任何 register 或 RAM；測試包含由前一投影的結果人工構造此狀態，但不是連續執行外部程式。x0 強制為零。

| PC | 原 bytes | 投影 |
|---|---|---|
| f09c | b240 | 從 live sp+12 讀 little-endian word 至 ra |
| f09e | 8547 | a5=1 |
| f0a0 | 17d7ff1f | a4=0x2000c0a0 |
| f0a4 | 2306f7ee | 向 a4-0x114（0x2000bf8c）寫 byte 1 |
| f0a8 | 0145 | a0=0 |
| f0aa | 4101 | sp 加 16，32-bit 回繞 |
| f0ac | 6ff07fd4 | 驗證後停止；tail 目標 0xedf2，不執行 |

RAM 以 byte 字典表示、地址 32-bit 回繞；讀寫共享，stack 讀可與後續 byte 寫重疊。缺少或拒絕任一 byte 時 fault，word 讀原子；嘗試事件在權限檢查前記錄，trace 包含故障指令，指令檢查故障則不包含該指令。Fault 保留完整寄存器、RAM、事件與 trace。code 和 RAM 分離；不模擬 alignment trap、MMIO、並行或硬體例外。

獨立直線預期比對完整狀態，包括多個任意及回繞 sp、stack 四個 byte 與目標 byte 的各種重疊、各讀取 byte 的拒絕與缺失、寫入拒絕與缺失；另驗證 BIN 雜湊與 tail JAL 目標。

逐指令逐 byte 變造（含 tail），以獨立直線 oracle 的「該 PC 執行前」checkpoint 比對 fault 原因、PC、全部 32 registers、RAM、events 和 trace，而非只檢查 PC；覆蓋四組 register 背景和一般、回繞、別名 sp。成功路徑另以五組背景核對完整狀態及保留 registers。

測試專用 `_mutant` 使用未變造的原 bytes，分別破壞保留 register、寫錯 byte 地址、漏掉 sp 的 32-bit 回繞，及把 fault 事件記錄移到權限檢查之後。各案例均由獨立 oracle 的完整結果或 fault 狀態差異偵測，而不是由 bytes gate 拒絕；錯地址案例亦映射錯誤目標，避免僅因缺頁而偵測。這些是有限樣例，不是所有輸入、別名、fault 組合或語意變造的窮舉。

```text
python -B experiments/v4160-c35a-offline/test_f058_zero_return.py
python -B -O experiments/v4160-c35a-offline/test_f058_zero_return.py
```

僅為合成狀態下的局部指令模型，不代表外部呼叫返回、可達性、真機行為或整體整合；不連接設備，不修改原 BIN 或舊檔。
