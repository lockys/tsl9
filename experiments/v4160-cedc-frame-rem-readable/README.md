# v4.1.60 `0xCEDC..0xD048`：紀錄轉 frame 與 frame 轉狀態

`frame_rem.c`（僅離線結構化描述；RAM `0x2000BF38..BF3B`＝`active`、`idx`、`step`、`count`；`BF44`／`BF45`、`GP+228`；ROM 表 `0x1A078`）：

- `0xCEDC` `rec_to_frame(msg)`：`active` 為 0 返回；`step != 255` 時 `step=(step+1)%3`，`step` 原值非 0 → 直接以 `a4=0` 組合；否則取 `a4=idx`、`count--`（歸零則 `active=0`）；`a4==5` 時 `msg[5]` 低 2 bits 設 1、`msg[4]&=0x8F`；其餘 `msg[4]=(msg[4]&0x8F)|((a4&7)<<4)`。之後 `msg[4]` 低 nibble＋1，`msg[3]=ROM[0x1A078 + (a4<<4) + nib]`，`0x12A08(msg)` 送出。
- `0xCF96` `frame_to_state(msg)`：`v=msg[5]>>5`；與 `BF44` 不同時更新、依 `GP+228`（1..4 範圍）與 `v` 呼叫 `0xE220(v+62, 1, 0)` 或（`v==1`）`0xCC54`＋`0xBCE0`，`GP+228=BF44` 並 `0x13C4E`；之後一律 `0xA00C(msg[7])`；`BF45 != msg[7]` 時更新，`BF44==4` 則 `0xF9EC()`，並 `0x13C4E`。

`test.py`（`rv.py`；7 個邊界 stub，ROM 表自 BIN 載入）120,000 組隨機 RAM／frame，涵蓋兩個函式：事件序列與引數（含送出的 12 bytes）、RAM 最終值皆與 Python 對應模型一致（`verification.json`）。第一次比對失敗原因為我誤認 `0xCF96` 在 `BF44` 相同時直接返回，原始碼其實跳到 `hold_step` 與 `BF45` 比對；已更正。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xD1B2` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-cedc-frame-rem-readable/test.py
```
