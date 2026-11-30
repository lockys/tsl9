# v4.1.60 `0x8614..0x888C`：連線／GATT 事件 callback

`gatt_event.c` 還原由初始化函式 `0x8E88` 註冊三次的事件 callback（`channel`＝a0，`ev`＝a1 事件遮罩；回傳清除已處理位元後的 `ev`）：

- **bit15（封包）**：`*(0x4006C)()` 取封包；若 `pkt[0]==176` 呼叫 `*(0x4012C)(pkt+8, pkt[4])`；釋放 `*(0x40068)(pkt)`；回傳 `0x8000 ^ ev`。
- **bit3**：`*(0x401A4)(channel, 0, ROM@0x19DE0)`。
- 其餘事件先以 `GP+148`／`GP+152` 的 channel byte 找槽位（找不到回傳 0）：
  - **bit0（起傳）**：槽記錄（1062 bytes，`0x2000B18C`＋槽×1062）的總長度 `u16@+2`、已送 `u16@+4`；`*(0x4013C)(handle, GP+128)==1` 且剩餘長度（有號）>0 時，chunk＝`min(剩餘, mtu-3)` 寫入 chunk 表（`0x2000BDF8`＋槽×8）`+2`，記錄 byte0＝10，`*(0x40050)(channel,2)`；否則清 `rec+2`。
  - **bit1（送下一塊）**：`rec[0]==0` 清 `rec+2`；否則 `*(0x40128)(handle,27,chunk,0,0)` 配置緩衝（存 `entry+4`），失敗則 `rec[0]--` 並 `*(0x40058)(channel,2,2)`；成功則 `*(0x4004C)` 複製 `rec+6+已送` 的 chunk 長度，檢查連線、寫 `entry+0＝GP+42`、`*(0x400D4)(handle,entry,0)`==0 即已送出累加並 `*(0x40050)(channel,1)`，否則 `*(0x4012C)(entry,27)`、`rec[0]--`、`*(0x40058)(channel,2,2)`。
  - **bit2**：`*(0x401A8)(handle,12,24,0,200,channel)`。

這是 `0x8A56` 排入送出槽的 frame 的實際傳送端（分 chunk 送出）。驗證中發現 `blt` 比較的是有號 `remain` 與無號 16-bit `mtu-3`；C 中因 `remain>0` 兩者一致。

`test.py`（`rv.py` 增補 `blt`／`bgez`／`blez`／`srai`／`xor`）在 12 個 provider 邊界停下，12,000 組隨機槽狀態（channel、handle、記錄長度、已送、chunk、提供者回傳）與事件遮罩（含 32 位元隨機值、bit15、各位元組合），核對全部事件序列、引數、回傳值，以及 2124 bytes 槽記錄與 16 bytes chunk 表的完整最終內容（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位／provider 語意為推測。`0x9008` 之後的函式留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-8614-gatt-event-readable/test.py
```
