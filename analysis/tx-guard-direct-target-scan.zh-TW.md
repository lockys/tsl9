# TX guard 外部直接跳入：離線 bounded scan

執行 `python scripts/scan-tx-direct-targets.py`。固定原始 ID2966 V4.1.60 decoded APP，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，映射 `[0x8000,0x1ac00)`；TX 範圍為 `[0x8a56,0x8b6e)`（280 bytes），內部 target 排除入口 `0x8a56`。

全映像每個半字位置分別解碼 RV32 JAL、合法 branch、C.J/C.JAL、C.BEQZ/C.BNEZ，及相鄰同一非零暫存器 AUIPC/JALR 的順序路徑目標。結果：**0 個外部至內部的編碼候選**。掃描並非線性反組譯，故覆蓋重疊半字位置；也會把資料當成可能的指令，沒有對資料屬性、指令邊界或可達性作宣稱。AUIPC/JALR 的值只在順序執行該配對時成立，直接進入 JALR 仍未解決。

共有 1178 個間接跳轉編碼候選（含可能資料及重疊編碼）；全部保留為 unresolved，並非 1178 個已證實指令。任意暫存器值、非相鄰配對、ROM/RAM 或映像外來源、動態修改等均未解析。沒有直接命中不證明 guard 安全；此掃描沒有硬體驗證。

`python -m unittest discover -s tests -p test_tx_direct_target_scan.py` 執行合成跳轉、配對突變及邊界／截斷測試。
