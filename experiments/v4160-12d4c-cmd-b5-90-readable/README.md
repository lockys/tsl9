# v4.1.60 `0x12D4C`：type-1「04 B5 62 5A」命令（回應）

`cmd_b5_90.c`（僅離線結構化描述）。接收消費者對 type-1、樣式 `04 B5 62`、`buf[5]==90` 記錄的處理：

- `buf[6] != 85` → 跳過。
- `buf[6] == 85` → 以 +76 複製整筆記錄（12 位元組）到輸出緩衝，把 `out[6]=86`、`out[11]=0`，再以 `frame_send`（`0x12A08`）回送。即收到 85、回應 86。

`test.py`：以 `rv.py` 從 `0x12C58` 驅動至此（佔用一格並設好 type-1 樣式與 `buf[5]=90`），與獨立 Python 模型比對 80,000 組、兩路徑（echo／skip）覆蓋：送出緩衝 12 位元組內容（含 `out[6]=86`、`out[11]=0`、其餘等於原記錄）一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-12d4c-cmd-b5-90-readable/test.py
```
