# v4.1.60 `0x8B6E..0x8C82`：連線槽事件處理

`conn.c` 還原兩個小函式：
- `0x8B6E`：以 `*(0x40174)(773, 1, &b)` 回報一個狀態 byte。
- `0x8B90`：事件處理。`op<2` 無動作；`op` 為 2／3 且 `m[2]==6` 時，以 `m+4` 的 u16 handle 在 `GP+150`／`GP+154` 找槽位，找到就把該槽 handle 設為 `0xFFFE`、回報狀態 1、呼叫 `0x13E0E(handle, 0)`；`op==4` 且 `m[2]==5` 時，取 `m+10` 的 u16 handle，選第一個空槽（`0xFFFE`）寫入，呼叫 `*(0x40050)(槽 byte, 4)` 與 `*(0x400D8)(handle, &247, 槽 byte)`，並依「是否仍有空槽」回報狀態；兩槽皆滿則改呼叫 `*(0x4017C)(handle)`。其餘直接返回。

`test.py`（`rv.py` 直譯器）在五個 callee 邊界停下：6,000 組隨機 op（含 32 位元隨機值）、槽位 handle、訊息，七條路徑（lt2、op23-no6、op23-nomatch、close、open、unk、other）的 callee 事件序列與引數、以及 `GP+150/154` 的最終值都與模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位／callee 語意為推測（看似 BLE 連線槽管理，未證實）。`0x8C82` 起的函式與 `0x8614` 事件函式留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-8b90-conn-readable/test.py
```
