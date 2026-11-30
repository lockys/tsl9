# v4.1.60 `0xA054..0xA204`：12-byte 接收 frame 處理器

`frame_rewrite.c`（僅離線結構化描述）還原對每個 12-byte 接收 frame 呼叫一次的處理函式：

1. 前置檢查 `0x1069E` 為 0 則返回。
2. `cond_a`＝（`0x8202` 啟用旗標成立時）`(msg[9] & 0xE0) == 0x40`；`cond_b`＝`(0x81DE & 2) ? 1 : msg[11] != 2`。
3. `GP+177`（active）與 `cond_a` 不同時：同步 `GP+177`／`GP+175`；`cond_a` 為 0 → `GP+170=0` 並取消兩個計時器（`0x9F74`、`0xA2EA`）；為 1 且 `cond_b` → `timer_start(0x9F74, 0, 6000, 0)`。
4. `0x8440`（`GP+364`）、`cond_a`、`cond_b` 皆成立才繼續：複製 frame；取 `0x81F8` 模式 byte，與 `GP+170` 比較並更新（模式變更時 `GP+176` 索引＋1 mod 4；模式為 0 → 取消 `0xA2EA`，否則 `timer_start(0xA2EA, 1, 2000, 0)`）；模式與 armed 均為 0 時結束。
5. 若 frame 的 12-bit 欄位（byte5 低 nibble、byte6）在 `[1961, 2139]` 內：依 `0x81EE`（1→1960、2→2140、否則表 `BIN 0x1AB48` 的 `{150,180,65386,65356}[GP+176] + 2050`，即 2050 ± 150／180）寫回該欄位，`byte7 = (b7 & 63) | 64`，`byte9` 低 nibble ＋1（循環計數），`byte10 = checksum(byte0..6)`（`0xED00`），再經 `0x12A08` 送出。

`test.py`（`rv.py` 增補 `snez`；`0x8202／81DE／8440／81F8／81EE` 等 leaf 真實執行，其餘 6 個 callee 為邊界 stub，ROM 表自 BIN 載入）20,000 組隨機 frame／狀態／設定：事件序列與引數、送出的 12-byte frame、`GP+170/175/176/177` 最終值皆與 Python 對應模型一致；其中 2,614 次實際送出（`verification.json`）。第一次比對失敗原因為測試記憶體缺少 ROM 表，已修正。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；各欄位在實體協定上的含義未由 BIN 證實，本說明只描述運算，不含任何使用指引。`0xA204` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-a054-frame-rewrite-readable/test.py
```
