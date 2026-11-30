# v4.1.60 `0x901A..0x9250`：軟體計時器表

`timer.c` 還原四個函式，共用 15 項、每項 12 bytes 的計時器表（`0x2000BE08`；`byte0`＝重複旗標、`u32@4`＝callback（0＝空）、`u32@8`＝參數；參數是 provider 封包，取代／取消時會被釋放）。`GP+166` 是 `0x907A` 向 provider 註冊 `0x901A` 為到期 callback 時取得的 channel id。

- `0x907A` `timer_init`：表清零 180 bytes；`GP+166 = register(0x901A)`。
- `0x901A` `timer_expire(mask)`：找 mask 中第一個置位的項目（0..14）；有 callback 就在（非重複項先釋放）之後呼叫 `cb(arg)`；回傳 `((1<<i) ^ mask) & 0xFFFF`，沒有置位回傳 0。
- `0x90B0` `timer_cancel(cb)`：找 callback 相同的項目，釋放參數、清除項目並尾呼叫 `*(0x4005C)(ch, 1<<i)`；找不到回傳 1。
- `0x9124` `timer_start(cb, repeat, interval, arg)`：`interval==0` 且有空項則立即觸發（`*(0x40050)`）；否則先找同 callback 的項目（先釋放舊參數）再找空項；`ticks = interval*1000/625`，重複者尾呼叫 `*(0x4022C)(ch, mask, ticks)`，否則 `*(0x40058)(ch, mask, ticks) == 0`；表滿回傳 1（原始 `0x924A` 為 2-byte 填充，真入口 `0x924C`，見 `resync.asm`）。

`test.py`（`rv.py` 增補 `sll`／`sra`／`divu`／`seqz`）在 7 個 provider 與 callback 邊界停下，5,000 組隨機計時器表／遮罩／參數核對事件序列、引數、回傳值與整張 15 項表的最終內容（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；provider 語意（以 1/625 為刻度的硬體計時）為推測。`0x9250` 以後為已還原的啟動序列與主迴圈；`0x9250+` 的其他區段留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-901a-timer-readable/test.py
```
