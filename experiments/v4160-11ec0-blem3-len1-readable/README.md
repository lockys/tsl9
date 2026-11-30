# v4.1.60 `0x11EC0..0x11EE2`：BLE-M3 的長度 1 命令

`blem3_len1.c`（僅離線結構化描述）。由 7 位元組解析器在 `packet[10] != 7` 時進入，處理長度 1 的命令：

- `packet[10] != 1` → 離開。
- `cmd[0] != 32` → 離開。
- 否則 id = `(key[0]<<24)|(key[1]<<16)|(key[2]<<8)|5`（低位元組固定 5）；依事件暫存區狀態去重（首次／確認／重複），與其他命令相同。

`test.py`：以 `rv.py` 從 `0x119C8` 驅動（控制 +60／0x838E 使流程經 BLE-M3 不相符抵達 `0x11D7C`，再以 `packet[10]!=7` 進入 `0x11EC0`），與獨立 Python 模型比對 200,000 組、四條路徑（new／confirm／dup／reject）覆蓋：呼叫序列與引數、暫存區 `0x2000BFCC/D0/D2/D3` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；其餘長度（5／2）與變體格式由不同裝置解析器進入，屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-11ec0-blem3-len1-readable/test.py
```
