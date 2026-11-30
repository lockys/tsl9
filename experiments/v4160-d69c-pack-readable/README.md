# v4.1.60 `0xD69C..0xD868`：40-bit 欄位打包與小函式

`pack.c`（僅離線結構化描述；GP+244..250 四個 u16、`GP+252` u32＋`GP+256` u32 低位元組、RAM `BF6A..BF6D`、`BF6E` code、`BF80` cmd）：

- `0xD69C` `pack_fields(msg)`：由 `msg[4..9]` 取四個 10-bit 欄位（`v1=m4>>4|(m5&63)<<4`、`v2=m6<<2|m5>>6`、`v3=(m8&3)<<8|m7`、`v4=(m9&15)<<6|m8>>2`）；與 `GP+244..250` 全相同則返回；否則存入並以 `v1` 位元 0..9、`v2` 10..19、`v3` 20..29、`v4` 低 2 bits 在 `GP+252` 位元 30..31、`v4>>2` 在 `GP+256` 低位元組，打包成 5 bytes 後尾呼叫 `0x13C4E`。`0xD754`：回傳 `GP+252` 位址；`0xD75A`：清零 5 bytes。
- `0xD76C`：`BF6A..BF6D` 四個 byte 皆為 2。`0xD7A4／D7B0／D7BC／D7C8`：`BF6E` ＝ 20／21／22／23。
- `0xD7D4(s0)`：`0x82A8(1,8,buf)` 讀第 8 筆；`buf[2]!=0` 時 `buf[3] |= (s0==0)+1` 並連送兩次。`0xD810`：依 `BF80`：24 → `rec_send2(0)`；25 → `0xF82C()`；26 → `rec_send2(1)`；1..19 → `BF6E=cmd`；之後 `BF80=0`。

`test.py`（`rv.py` 增補暫存器版 `and`；5 個邊界 stub）100,000 組隨機 RAM／frame，涵蓋 10 個進入點，含「全部欄位相同」的不變更路徑：事件序列與引數、u16／u32 欄位與位元組最終值皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位實體意義未由 BIN 證實。`0xD868` 起留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-d69c-pack-readable/test.py
```
