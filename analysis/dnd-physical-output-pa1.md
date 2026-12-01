# 免打擾（DND）的實體輸出：GPIO PA1 閃爍

> 離線靜態重建結論。對象 V4.1.60（CH32V208，映像基底 0x8000）。未執行、未碰硬體；
> 語義/行為/實體效果未經實機驗證。

這份把先前長期開放的問題收尾：「寫入 `0x2000BF0C` 的免打擾請求碼，最終如何變成硬體送出的
訊號？」答案是 **GPIO PA1 的軟體切換（週期翻轉 = 閃爍）**，不是硬體 PWM。

## 完整鏈路

**請求端（`experiments/tsl9-contract-model/src/dnd_actions.c`）**
- `select_pending()` 讀設定/狀態（`GP+188/182/186`，`GP=0x20004000`）算出 request 碼，寫入
  `0x2000BF0C`（site `0xb578`）。
- `interval()` 依 `n` 算週期 `base = n<=1?2000 : n==2?3000 : (n-2)*5000`（`cfg&1` 時加
  `random%mod` 抖動），並透過排程/時基產生週期事件。`dnd_actions.c` 內對 `0x40000400`
  一帶（CH32V208 APB1 的 TIM3）的 MMIO 屬**時基/脈衝時序**層，不是輸出腳本身。

**輸出端（`experiments/v4160-9ae4-gpio-pa1-drive-cluster-readable` +
`experiments/v4160-9b4e-pa1-drive-start-readable`，均經 rv.py 差異驗證）**

GPIOA block 於 `0x40010800`：`ODR +0x0C`、`BSRR +0x10`、`BRR +0x14`；PA1 = bit1（值 2）。
軟體閂鎖旗標 `[gp+168]`。

| 函式 | 行為 |
|---|---|
| `0x9B4E` 啟動 | `[gp+168]=0`；若 `conn[3]&16` → `sched_add(&0x9AD2, 0, 5000)` 掛 5000-tick 週期計時器；`gpio_cfg_9a24(0x40010800, pin=2, mode=16)` 設 PA1 輸出；尾呼叫 `0x9AF0` 設 PA1 |
| `0x9AF0` | `if([gp+168]==0) BSRR=2;`（未閂鎖時設 PA1） |
| `0x9AE4` | `BRR=2;`（清 PA1） |
| `0x9B36`（計時回呼 `0x9AD2`） | `if([gp+168]==0) ODR ^= 2;`（**每 5000 tick 翻轉 PA1 = 閃爍**） |
| `0x9B02(on)` | 取消 `0x9AD2` 計時器；`[gp+168]=on`；`on? BRR=2 : 0x9AF0()`（閂鎖→清；釋放→設） |

驗證：`0x9AE4`(2k)、`0x9AF0`(4k)、`0x9B36`(4k)、`0x9B02`(8k)、`0x9B4E`(20k) 的 rv.py
案例全過（邊界注入於 `0x9124` 排程與 `0x9A24` GPIO config）。

**結論**：免打擾訊號 = **PA1 以 5000-tick 週期翻轉的輸出**（推測驅動指示 LED/訊號腳），
由排程計時回呼切換 GPIOA 暫存器，並以 `[gp+168]` 閂鎖開關。

## 純韌體重現/修改所需（三項 init）

1. **時脈致能**：GPIOA 在 APB2 → `RCC APB2PCENR = 0x40021018`，設 GPIOA 致能位。位址已在
   重建資料中出現。
2. **GPIO 設定**：已重建的 `0x9A24 gpio_cfg(0x40010800, 2, 16)` 把 PA1 設為輸出；或直接寫
   `CFGLR` 中 PA1 的 4-bit 欄位。
3. **「PWM 模式」不適用**：輸出是軟體 `ODR ^= 2` 翻轉，非硬體 PWM；不需 CHCTLR2/CCER。

**唯一真正剩餘依賴 = 週期 tick 來源**：`0x9124` sched_add / cancel 是 resident/ROM 排程服務。
只要有任一週期 tick（自設 timer IRQ，或借用 DND 本就在配的 TIM3 時基）即可自行翻轉 PA1 取代之。

### 簡化版配方（純韌體，核心不需 ROM）
```
RCC->APB2PCENR |= (GPIOA clock bit);     // 0x40021018
gpio_cfg(0x40010800, PA1, output);        // 0x9A24 或直接寫 CFGLR
on_tick():  if(!latch) GPIOA->ODR ^= 2;   // 翻轉 PA1 = 閃爍（週期由 tick 來源決定）
set_dnd(on): latch = on; on? (BRR=2) : (BSRR=2);   // 0x9B02 行為
```

## 限制
- contract model（`dnd_actions.c`）的 `io.read/write/schedule/call` 為抽象介面；上述位址/位移
  為具體證據，但模型本身不等於原機執行。
- PA1 實際接到哪個外部元件（LED/蜂鳴/訊號線）未經實機確認；5000-tick 的實際時間取決於時基
  時脈，未證。
- 全程離線靜態；產出未經實機驗證、不可燒錄；語義與實體效果未證。
