# V4.1.60 d4e0 靜態 provenance（turn 10）

離線只讀參考 BIN 和 formal source，不執行 target 或使用硬體；source 是重建意圖，不是 BIN 來源或執行的獨立證明。BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；三個 source 路徑和 SHA-256 見 `probe.py`。本地 pin 非外部真實性認證。

假設 file offset 0 對應 RV32 位址 0x8000，範圍 [0x8000,0x1ac00)，不證明實際載入映射。以小端解碼原始 bytes：

* d4e0 `17f5ff1f 034545a8 8280`：AUIPC x10, 0x1ffff；LBU x10, -1404(x10)；C.JR ra。有效位址 `(0xd4e0 + 0x1ffff000 - 1404) mod 2^32 = 0x2000bf64`。這是條件於指令解讀的靜態計算，不證明記憶體可讀或其值。
* 相同目標的相鄰 AUIPC + LBU/SB raw candidates：d4a8 `97f6ff1f83c6c6ab`（LBU x13，offset -1348）、d4c0 `97f6ff1f2382f6aa`（SB x15，offset -1372）、d4e0。此有限掃描無 LUI 命中。
* JAL raw candidates：13870 `ef901fc7`，offset -25488；146fc `ef805fde`，offset -29212；兩者 rd=x1，計算 target d4e0。這是提取的候選 call instruction，並非 runtime caller identity。

逐 16-bit aligned 位置掃描完整落入映射的相鄰 32-bit AUIPC/LUI + LBU/SB（非零且一致 base register），及 32-bit JAL targeting d4e0；完整列出 raw candidates。因沒有在本次建立獨立指令邊界證據，`confirmed_code` 為空；窗口與 source pin 不把原始 pattern 升格為已確認 code。零命中僅適用上述有限模式，並不排除非相鄰形成、壓縮指令、間接呼叫、其他映射或 runtime 修改，更不證初始化、執行、全程或 caller 身分。

## 驗證

```
python -B experiments/v4160-d4e0-provenance-turn10/test_probe.py
python -OB experiments/v4160-d4e0-provenance-turn10/test_probe.py
python -B experiments/v4160-d4e0-provenance-turn10/probe.py
python -OB experiments/v4160-d4e0-provenance-turn10/probe.py
```

測試真 BIN 各固定窗口逐 byte 記憶體 corruption、各 source/BIN identity corruption、signed immediate、暫存器、opcode、wrap、截斷和 CLI。成功結果 `bounded_scan_checks_passed: true` 但 `passed: false`、exit 1；錯誤兩者 false 並 exit 1。檢查使用例外而非 assert，`-O` 不消除。無修改原 BIN、src 或舊實驗。
