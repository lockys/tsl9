# v4.1.60 `0xB5C6..0xB730`：欄位提交、紀錄轉送與輪詢小函式

`misc.c`（僅離線結構化描述；U 區塊 `0x2000BEEC`、V 區塊 `0x2000BF00`：`+0/+1` 兩個輪詢旗標、`+12` code；來源 byte 在 `0x2000C233`／`0x2000C234`）：

- `0xB5C6`：把 `b_cur`／`a_cur` 複製到 `b_want`／`a_want`。`0xB5E0`：清零 16 bytes（`U`）。
- `0xB5F6` `record_forward`：以 `0x82A8(1, 10, buf)` 讀取第 10 筆 12-byte 記錄；`buf[2]==0` 返回；否則 `0xC7E8(&buf[-1])` 回傳 r 非 0 時：kind 7／8 → `buf[9]` bit4 ＝ (r==1)；其他 kind → `buf[8]` 高 2 bits ＝ (r==1 ? 2 : 1)；再 `0x12A08(buf)` 送出。
- `0xB664`（`(b233&96)==64`）、`0xB6A8`（`(b234&48)==32`）與 `0xB67A`／`0xB6BC`：取樣旗標，條件成立時 `timer_start(自身, 0, 100, 0)` 自我重排。
- `0xB6EA`：存 code；`0xB6F4`：code 為 1..18 時先 `0x171DE()`，≤11 或 ==18 再 `0x9FC8()`，最後存 code。

`test.py`（`rv.py`；7 個邊界 stub）60,000 組隨機 RAM／kind／記錄／callee 回傳，涵蓋 9 種進入點：事件序列與引數（含送出的 12 bytes）、U／V 區塊最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xB730` 起（較大的 frame 處理）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-b5c6-misc-readable/test.py
```
