# v4.1.60 `0x979E..0x9958`：音調序列計時器中斷

`tone_isr.c` 還原播放序列的計時器中斷（以 `mret` 返回），讀取上一批 profile 建立器寫入的狀態區塊 `S`（`0x2000BEBC`：`+0` 到期時間、`+4` 啟用／音量、`+5` phase、`+6` 目前項目、`+8` 重複延遲、`+12` 完成 callback、`+16` 序列緩衝）與 `0x40000400` 計時區塊暫存器（狀態 `+16`、週期 `+44`、佔空 `+60`）。

流程：狀態 bit0 為 0 直接返回；否則清 bit0，若 `now < deadline` 返回；依 phase：

- **0（開始發音）**：`period = 1000000/頻率 − 1`（頻率為 0 時有號除零得 −1，故為 `0xFFFE`）；`duty = 啟用 ? 200 : cfg[2]`，並夾到 ≤200；`deadline = now + 時長`；phase 1。
- **1（靜音）**：`duty = 0`；`deadline = now + 間隔`；phase 2。
- **2**：`index++`；下一項頻率非 0 → phase 0；否則（序列結束）釋放緩衝，若 `repeat_delay != 0` → `deadline = now + repeat_delay`、清 repeat、phase 3；否則停止硬體（`0x93EE`）。
- **3**：停止硬體；有完成 callback 則清除並呼叫 `cb(0)`；`啟用 = 0`。

`test.py`（`rv.py` 增補有號 `div`，`mret` 作為結束標記）10,000 組隨機狀態（phase 0..4、到期前後、頻率為 0 的項目、不同 cfg／音量）：事件序列（tick、free、cb）、`S` 區塊、計時器暫存器與序列緩衝的最終內容皆與 Python 對應模型一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；「蜂鳴器」用途與 1 MHz 時脈為推測。`0x9958` 起的硬體初始化函式留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-979e-tone-isr-readable/test.py
```
