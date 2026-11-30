# v4.1.60 `0x11D7C..0x11DCC`：BLE-M3 的 7 位元組命令解析

`blem3_cmd7.c`（僅離線結構化描述）。BLE-M3 裝置長度 7 的命令解析：

- `packet[10] != 7` → 其他長度處理（`0x11EC0`，後續批次）。
- 要求 `cmd[0]==7`、`cmd[1]==7`、`cmd[6]==1`，否則離開。
- `cmd[2] != 112`（'p'）→ `0x11E3E`；`cmd[3] != 7` → 離開；`cmd[4] != 244` 或 `cmd[5] != 2` → `0x11E78`。
- 全部符合時 id = `(key[0]<<24)|(key[1]<<16)|(key[2]<<8)`（低位元組為 0）；id 非 0 時依事件暫存區狀態去重（首次／確認／重複），與其他命令相同。

`test.py`：以 `rv.py` 從 `0x119C8` 驅動（控制 +60／0x838E 使流程經 BLE-M3 不相符抵達 `0x11D7C`），與獨立 Python 模型比對 200,000 組、四類結果（otherlen／c2oth／c4oth／cmd，cmd 內含去重三路）覆蓋：呼叫序列與引數、暫存區 `0x2000BFCC/D0/D2/D3` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；其他長度（5／2 等）與 `cmd[2]/cmd[4]` 變體格式屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-11d7c-blem3-cmd7-readable/test.py
```
