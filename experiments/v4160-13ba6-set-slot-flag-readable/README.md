# v4.1.60 `0x13BA6`：依 id 設定槽旗標

`set_slot_flag.c`（僅離線結構化描述）。在 `0x2000C794` 表格中依 `id` 尋找槽，找到則把 `val` 寫入該槽旗標位元組（`+5`）。槽 0 的 id 在 `base+2`（旗標 `+5`），槽 1 的 id 在 `base+6`（旗標 `+9`）；槽 0 優先，無相符則不變動。

`test.py`：以 `rv.py` 從 `0x13BA6` 執行原始指令，隨機化表格並偏置查詢 id（相符槽 0／槽 1／不符），與獨立模型比對 20,000 組：相符槽的旗標被設為 `val`、其餘位元組不變（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-13ba6-set-slot-flag-readable/test.py
```
