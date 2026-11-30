# v4.1.60 小型 leaf 批次 1（`0x81AA..0x8248`）可讀 C

`leaves.c` 把九個 leaf 還原為可讀 C：`81aa`、`81b0`、`81ca`、`81de`、`81ee`、`81f8`、`8202`、`820c`、`821e`（`821e` 以上為本批語意，`81b0` 呼叫 `*(0x4007c)` 的 provider，結果 ×10 再右移 4；`81ca` 再乘 1000）。

`test.py` 以最小 RV32 直譯器執行原指令（取自已逐 byte 驗證的 `analysis/v4160-full-disassembly/linear.asm`），與 C 語意的 Python 對應實作隨機比對：24,000 次比較全部一致，結果見 `verification.json`。

限制：`leaves.c` 尚未用 C 編譯器編譯（本機無可用編譯器），只以語意對照驗證；GP 偏移（167／84／193）的欄位名稱為推測；provider 內容與 RAM 位址的用途未由 BIN 證實。僅離線靜態分析，不執行 BIN、不連接硬體。

```sh
python -I experiments/v4160-leaf-batch1-readable/test.py
```
