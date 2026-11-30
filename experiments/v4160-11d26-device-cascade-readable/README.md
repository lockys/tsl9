# v4.1.60 `0x11D26..0x11D7C`：裝置名稱串接分派

`device_cascade.c`（僅離線結構化描述）。在「BT KeyBoard」名稱相符後進入的裝置名稱串接：

- 依序以 +60 比對 MK424、QGSQ、MINI_KEYBOARD；其中任一不相符即走共用的 8 位元組按鍵解析（`0x11CDC`，前一批次）。
- 三者皆相符時再比對 BLE-M3：相符 → `0x11EE4`；不相符 → 7 位元組命令解析（`0x11D7C`）。

三個去向皆屬各自批次。

`test.py`：以 `rv.py` 從 `0x119C8` 驅動（控制 +60／0x838E 使流程抵達 `0x11D26`），與獨立 Python 模型比對 200,000 組、三條路徑（button／blem3／cmd7）覆蓋：含前置識別鏈在內的完整 +60 呼叫序列與引數、結果去向一致（`verification.json`）。

備註：原始 `0x11D78` 的 `beqz` 為 4 位元組分支，先前以 2 位元組誤判使 fallback 位址偏移；已更正為 `0x11D7C`。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；三個去向本體屬各自批次（按鍵解析已完成）。僅離線靜態分析。

```sh
python -I experiments/v4160-11d26-device-cascade-readable/test.py
```
