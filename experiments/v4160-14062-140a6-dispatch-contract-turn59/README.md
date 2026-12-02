# 0x14062 → 0x140a6 bounded dispatch contract — turn 59

離線、受限 ISO C 候選：串接 turn57、turn58，輸入 `a1` 是完整 `uint32_t`，並未假設 byte。靜態出口：

| 條件 | 出口 |
|---|---|
| a1 = 0x45, 0x52, 0x53, 0x55, 0x57 | 0x1408e，表示後續 call target 0x9c4a 和保留的 a0/a1/a2/a3 |
| a1 = 0xa8 | 0x14122 |
| a1 > 0xa8 | 0x140dc |
| 其餘 | 0x140ba |

此表來自手工閱讀固定指令及 independently decoded branch 欄位；不執行候選以驗證此表。`0x1408e` 的呼叫只表示目標與輸入，並不代表執行或其返回結果。其他出口的後續不在契約內。這不是完整 ABI、控制流、記憶體效果或 pure-C binary 證據；不聲稱整個函式等價。

`check.py` 假設 BIN offset 0 對應 PC 0x8000、RV32 little endian。固定整個實際 BIN SHA-256 與 turn57/58 指令 windows；獨立由位元欄位解 8 個 branch、JAL 及 2 個 ADDI，包括 branch 寄存器、比較類型及 signed immediate 的目的地。其餘 window 位元只以 bytes 鎖定，語意為手工解讀。逐位翻轉各 11 條解碼指令共 352 位，在記憶體副本直接呼叫 decoder，繞過 bytes/hash 身分 guard。候選與兩個舊候選、兩個 native source 皆按完整內容 hash 固定；候選 guard 額外拒絕拼行與 trigraph 風險，四個候選內容突變須被拒絕。這是嚴格 source delta 白名單，不是一般 C parser 或語意證明。

所有六個輸入都在檢查前後各自嘗試 hash，失敗路徑亦經 `finally` 執行後置 snapshot；缺檔、pin 不符、前後差異均令 local_checks false。此為兩個時間點證據，不保證瞬時未變，也不涵蓋其他檔案。全域永遠 `passed: false`、CLI exit 1；未編譯或執行 C、target、ISA，也未模擬或操作硬體。

使用工具索引的 Python：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-14062-140a6-dispatch-contract-turn59/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O experiments/v4160-14062-140a6-dispatch-contract-turn59/check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe experiments/v4160-14062-140a6-dispatch-contract-turn59/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O experiments/v4160-14062-140a6-dispatch-contract-turn59/test_check.py
```

前兩者應 local_checks true、passed false、exit 1；後兩者 tests 成功 exit 0。
