# v4.1.60 `0x12A08`：frame_send（整份映像共用的幀送出）

`frame_send.c`（僅離線結構化描述）。這是前面眾多批次都以邊界引用的 `0x12A08`，現在還原其本體：

- 閘門 1：`0x81AA()`（連線是否成立）；為 0 且 `frame[0..1] != 1` 時直接返回。
- 閘門 2：`0x821E(0)`（輸出是否就緒）；為 0 時返回。
- `frame[11] != 0` → 走替代送出路徑 `0x16B7C(frame)`。
- 否則組一個小標頭緩衝（`buf[0..1]=frame[0..1]`、`buf[10]=frame[2]`），以 +76 複製 `frame[2]` 個 payload 位元組（`frame+3`→`buf+11`），再交給輸出端 `0x18CA4(0x40006400, buf)`。

`test.py`：以 `rv.py` 從 `0x12A08` 執行原始指令（閘門回傳控制，+76 在驅動中實際複製，`0x16B7C`／`0x18CA4` 為邊界／終點），與獨立 Python 模型比對 150,000 組、四條路徑（gate1／gate2／alt／normal）覆蓋：呼叫序列與引數、送出緩衝標頭與 payload 長度一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`0x18CA4` 輸出端（`0x40006400`）本體屬其自身函式。僅離線靜態分析。

```sh
python -I experiments/v4160-12a08-frame-send-readable/test.py
```
