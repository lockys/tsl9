# v4.1.60 `0x93AA..0x954E`：週期序列 profile 建立器

`profile.c` 還原一組共用狀態區塊 `S`（`0x2000BEBC`）的函式：`+0` u32（啟動時清零）、`+4` 啟用旗標、`+5/+6` 兩個 byte、`+8` u16 值、`+12` u32 context、`+16` 緩衝區指標（由 provider 配置，每項 6 bytes＝3 個 u16）。硬體為 16-bit 計時區塊暫存器（`0x40000400/424/42C/43C`）。

- `0x93AA` `profile_hw_start`：`cfg[2] | S.enabled` 非 0 時，清 `S+6/5/0`、`reg424=0`、`reg400 |= 1`。
- `0x93EE` `profile_hw_stop`：`reg42C=0xFFFF`、`reg43C=0`、`reg400 &= ~1`。
- `0x9410` `profile_alloc(n)`：已有緩衝則釋放（`*(0x40068)`）、清緩衝指標與 `S+12`、停止硬體；再尾呼叫 `*(0x40070)(n*6)` 配置。
- `0x9454` `profile_set(idx)`：`idx<=19` 配 `idx+1` 項，前 `idx` 項為 `{3000,40,80}`，第 `idx` 項首欄 0；`idx>19` 配 2 項 `{3000, idx, 0, 0}`；之後啟動硬體；配置失敗直接返回。
- `0x94EE` `profile_enable(cb, ctx, value)`：`S.enabled=1`、`S+8=value`、`S+12=ctx`，尾呼叫 `cb(0)`。
- `0x9508` `profile_fixed3`：3 項固定值 `{435,80,80, 435,130,0, 0}`，之後啟動。

`test.py`（`rv.py` 增補 `ori`；provider 為 free／alloc／cb 邊界）4,000 組隨機狀態區塊、cfg、配置結果：事件序列、`S` 區塊 24 bytes、硬體暫存器 80 bytes 與緩衝區內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；數值（3000/40/80、435/130）的物理意義未由 BIN 證實。`0x954E` 起與後續類似的 profile 函式（`0x9550`…）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-93aa-profile-readable/test.py
```
