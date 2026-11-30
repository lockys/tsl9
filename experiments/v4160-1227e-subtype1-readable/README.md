# v4.1.60 `0x1227E..0x12290`：封包子類型 1 處理

`subtype1.c`（僅離線結構化描述）。inbound 封包處理在 `packet[4]==1` 時：`packet[8]==18`（18 位元組長度標記）時呼叫連線記錄管理 `conn_manage(idx, 0)`（`0x10EB2`），否則略過；之後由呼叫端走共同出口（`+300`、`+104`）。

`test.py`：以 `rv.py` 從 `0x119C8` 驅動（配對 slot、`packet[4]=1`），與獨立 Python 模型比對 120,000 組、兩條路徑（manage／skip）覆蓋：呼叫序列與引數一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-1227e-subtype1-readable/test.py
```
