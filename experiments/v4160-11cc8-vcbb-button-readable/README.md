# v4.1.60 `0x11CC8..0x11D24`：VC-BB 鍵盤裝置按鍵解析

`vcbb_button.c`（僅離線結構化描述）。VC-BB 分支的按鍵解析：

- 名稱與「BT KeyBoard」比對（+60）：相符 → 更多裝置名稱分派樹（`0x11D26`，後續批次）。
- `packet[10] != 8` → 非 8 位元組回報的 fallback（`0x11DCE`，後續批次）。
- 否則：要求 `cmd[1,3,4,5,6,7]` 皆為 0（保留位元組）；id = `(key[0]<<24)|(key[1]<<16)|(cmd[0]<<8)|cmd[2]`。
- id 非 0 時依事件暫存區狀態去重（三路：首次鎖存／同 id 確認／其他），與其他命令相同。

`test.py`：以 `rv.py` 從 `0x119C8` 驅動（控制 +60／0x838E 使流程抵達 `0x11CC8`），與獨立 Python 模型比對 200,000 組、六條路徑（more／other／reject／new／confirm／dup）覆蓋：呼叫序列與引數、暫存區 `0x2000BFCC/D0/D2/D3` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；更多裝置名稱分派與非 8 位元組 fallback 本體屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-11cc8-vcbb-button-readable/test.py
```
